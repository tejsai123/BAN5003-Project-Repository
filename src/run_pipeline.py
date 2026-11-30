import os
from sklearn.base import clone
from pathlib import Path
import numpy as np
import pandas as pd
import psycopg2
import matplotlib.pyplot as plt
from dotenv import load_dotenv
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import HistGradientBoostingClassifier

np.random.seed(42)
RANDOM_STATE = 42

REPO_ROOT = Path(__file__).resolve().parents[1]
SQL_DIR = REPO_ROOT / "sql"
DATA_DIR = REPO_ROOT / "data"
OUTPUT_DIR = REPO_ROOT / "outputs"
DATA_DIR.mkdir(exist_ok=True)
OUTPUT_DIR.mkdir(exist_ok=True)

load_dotenv(REPO_ROOT / ".env")


def get_connection():
    return psycopg2.connect(
        host=os.getenv("DB_HOST", "localhost"),
        port=os.getenv("DB_PORT", "5432"),
        dbname=os.getenv("DB_NAME", "BAN5003"),
        user=os.getenv("DB_USER", "postgres"),
        password=os.getenv("DB_PASSWORD", ""),
    )


def run_sql_file(conn, filename: str) -> pd.DataFrame:
    query = (SQL_DIR / filename).read_text(encoding="utf-8")
    return pd.read_sql_query(query, conn)


def precision_recall_at_top_k(y_true: np.ndarray, y_scores: np.ndarray, top_pct: float = 0.05):
    k = max(1, int(np.floor(len(y_true) * top_pct)))
    top_idx = np.argsort(y_scores)[::-1][:k]
    hits = y_true[top_idx].sum()
    precision = hits / k
    recall = hits / max(1, y_true.sum())
    lift = precision / max(1e-9, y_true.mean())
    return precision, recall, lift, k


def main():
    orders_csv = DATA_DIR / "orders_extracted.csv"
    reviews_csv = DATA_DIR / "review_impact.csv"

    if (
        os.getenv("USE_LOCAL_CSV", "false").lower() == "true"
        and orders_csv.exists()
        and reviews_csv.exists()
    ):
        df = pd.read_csv(orders_csv)
        review_df = pd.read_csv(reviews_csv)
    else:
        with get_connection() as conn:
            base_check = run_sql_file(conn, "01_base_orders.sql")
            print("Base query check:\n", base_check)
            df = run_sql_file(conn, "02_full_orders_extract.sql")
            review_df = run_sql_file(conn, "03_review_impact.sql")
        df.to_csv(orders_csv, index=False)
        review_df.to_csv(reviews_csv, index=False)

    review_df.to_csv(OUTPUT_DIR / "review_impact_summary.csv", index=False)

    ts_cols = [
        "order_purchase_timestamp",
        "order_delivered_carrier_date",
        "order_estimated_delivery_date",
        "order_delivered_customer_date",
        "latest_shipping_limit_date",
    ]
    for col in ts_cols:
        df[col] = pd.to_datetime(df[col])

    valid_mask = (df["order_delivered_carrier_date"] >= df["order_purchase_timestamp"]) & (
        df["order_delivered_carrier_date"] <= df["order_delivered_customer_date"]
    )
    dropped_count = (~valid_mask).sum()
    df = df[valid_mask].sort_values("order_purchase_timestamp").reset_index(drop=True)
    print(f"Dropped {dropped_count} bad-timestamp orders. Clean rows: {len(df)}")

           # Verify that each order appears only once
    duplicate_count = df["order_id"].duplicated().sum()

    if duplicate_count > 0:
        raise ValueError(f"Found {duplicate_count} duplicate order IDs.")

    print("Order ID uniqueness check passed.")

    df["days_purchase_to_handoff"] = (
        df["order_delivered_carrier_date"] - df["order_purchase_timestamp"]
    ).dt.total_seconds() / 86400.0
    df["days_past_shipping_limit"] = (
        df["order_delivered_carrier_date"] - df["latest_shipping_limit_date"]
    ).dt.total_seconds() / 86400.0
    df["days_left_until_promise"] = (
        df["order_estimated_delivery_date"] - df["order_delivered_carrier_date"]
    ).dt.total_seconds() / 86400.0

    numeric_features = [
        "days_purchase_to_handoff",
        "days_past_shipping_limit",
        "days_left_until_promise",
        "is_same_state",
        "item_count",
        "seller_count",
        "total_price",
        "total_freight",
        "total_weight_g",
    ]
    categorical_features = ["customer_state", "seller_state"]
    feature_cols = numeric_features + categorical_features

    n = len(df)
    train_end = int(n * 0.70)
    val_end = int(n * 0.85)

    train_df = df.iloc[:train_end].copy()
    val_df = df.iloc[train_end:val_end].copy()
    test_df = df.iloc[val_end:].copy()
    
    # Calculate weight medians using training data only
    category_medians = train_df.groupby("primary_category")["total_weight_g"].median()
    overall_median = train_df["total_weight_g"].median()

    # Apply training medians to all three datasets
    for split_df in [train_df, val_df, test_df]:
        split_df["total_weight_g"] = split_df["total_weight_g"].fillna(
            split_df["primary_category"].map(category_medians)
        )
        split_df["total_weight_g"] = split_df["total_weight_g"].fillna(overall_median)
    
    preprocessor = ColumnTransformer(
        transformers=[
            (
                "num",
                Pipeline([("imputer", SimpleImputer(strategy="median")), ("scaler", StandardScaler())]),
                numeric_features,
            ),
            (
                "cat",
                OneHotEncoder(handle_unknown="ignore", sparse_output=False),
                categorical_features,
            ),
        ]
    )

    lr_pipeline = Pipeline(
        [
            ("prep", clone(preprocessor)),
            ("clf", LogisticRegression(max_iter=1000, random_state=RANDOM_STATE)),
        ]
    )
    hgb_pipeline = Pipeline(
        [
            ("prep", clone(preprocessor)),
            ("clf", HistGradientBoostingClassifier(random_state=RANDOM_STATE)),
        ]
    )

    lr_pipeline.fit(train_df[feature_cols], train_df["is_late"])
    hgb_pipeline.fit(train_df[feature_cols], train_df["is_late"])

    results = []
    for name, model in [("LogisticRegression", lr_pipeline), ("HistGradientBoosting", hgb_pipeline)]:
        val_probs = model.predict_proba(val_df[feature_cols])[:, 1]
        p5, r5, lift5, k5 = precision_recall_at_top_k(val_df["is_late"].values, val_probs, 0.05)
        results.append(
            {
                "split": "validation",
                "model": name,
                "n_orders": len(val_df),
                "top_5_pct_count": k5,
                "precision_at_5_pct": round(p5, 4),
                "recall_at_5_pct": round(r5, 4),
                "lift_at_5_pct": round(lift5, 2),
            }
        )

    val_res_df = pd.DataFrame(results)
    champion_name = val_res_df.sort_values("precision_at_5_pct", ascending=False).iloc[0]["model"]
    champion_model = lr_pipeline if champion_name == "LogisticRegression" else hgb_pipeline

    test_probs = champion_model.predict_proba(test_df[feature_cols])[:, 1]
    test_df["late_risk_score"] = test_probs
    p5_t, r5_t, lift5_t, k5_t = precision_recall_at_top_k(test_df["is_late"].values, test_probs, 0.05)
    results.append(
        {
            "split": "test",
            "model": champion_name,
            "n_orders": len(test_df),
            "top_5_pct_count": k5_t,
            "precision_at_5_pct": round(p5_t, 4),
            "recall_at_5_pct": round(r5_t, 4),
            "lift_at_5_pct": round(lift5_t, 2),
        }
    )

    metrics_df = pd.DataFrame(results)
    metrics_df.to_csv(OUTPUT_DIR / "model_metrics.csv", index=False)
    print("\nModel Evaluation Summary:\n", metrics_df)

    last_week_cutoff = test_df["order_delivered_carrier_date"].max() - pd.Timedelta(days=7)
    recent_week = test_df[test_df["order_delivered_carrier_date"] >= last_week_cutoff].copy()
    top_n = max(1, int(np.floor(len(recent_week) * 0.05)))
    call_list = recent_week.sort_values("late_risk_score", ascending=False).head(top_n)
    call_list[
        [
            "order_id",
            "late_risk_score",
            "days_past_shipping_limit",
            "days_left_until_promise",
            "is_same_state",
            "customer_state",
            "seller_state",
        ]
    ].to_csv(OUTPUT_DIR / "sample_weekly_call_list.csv", index=False)

    fig, ax = plt.subplots(figsize=(7, 4.5))
    labels = ["On-Time Deliveries", "Late Deliveries"]
    pcts = [
        review_df.loc[review_df["is_late"] == 0, "low_star_pct"].values[0],
        review_df.loc[review_df["is_late"] == 1, "low_star_pct"].values[0],
    ]
    bars = ax.bar(labels, pcts, color=["#2b5c8f", "#c0392b"], width=0.5)
    ax.set_ylabel("1- or 2-Star Review Rate (%)")
    ax.set_title("Late Deliveries Spike 1- and 2-Star Reviews")
    ax.set_ylim(0, max(pcts) * 1.2)
    for bar, val in zip(bars, pcts):
        ax.text(bar.get_x() + bar.get_width() / 2, val + 1.5, f"{val:.1f}%", ha="center", fontweight="bold")
    plt.tight_layout()
    plt.savefig(OUTPUT_DIR / "chart_review_impact.png", dpi=200)
    plt.close()

    ohe_names = lr_pipeline.named_steps["prep"].named_transformers_["cat"].get_feature_names_out(categorical_features)
    all_names = np.concatenate([numeric_features, ohe_names])
    coefs = lr_pipeline.named_steps["clf"].coef_[0]
    coef_df = pd.DataFrame({"feature": all_names, "coef": coefs})
    top_drivers = coef_df.reindex(coef_df["coef"].abs().sort_values(ascending=False).index).head(10)

    fig, ax = plt.subplots(figsize=(8, 5))
    colors = ["#c0392b" if c > 0 else "#2b5c8f" for c in top_drivers["coef"][::-1]]
    ax.barh(top_drivers["feature"][::-1], top_drivers["coef"][::-1], color=colors)
    ax.set_xlabel("Standardized Log-Odds Coefficient")
    ax.set_title("Top 10 Drivers of Late Delivery Risk (Logistic Regression)")
    plt.tight_layout()
    plt.savefig(OUTPUT_DIR / "chart_feature_drivers.png", dpi=200)
    plt.close()


if __name__ == "__main__":
    main()
