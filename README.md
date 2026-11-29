# Which Newly Shipped Olist Orders Should Customer Experience Contact Before They Arrive Late?

**Executive Summary:** About **7%** of delivered Olist orders arrive after the delivery date promised at checkout, and those late deliveries receive 1- or 2-star reviews **61%** of the time compared to just **9%** for on-time orders. To help VP of Customer Experience Camila Rocha intervene before customers complain, we built a reproducible, leakage-free classification pipeline (`np.random.seed(42)` and `random_state=42`) that scores orders on the exact day of carrier handoff (`order_delivered_carrier_date`). By ranking weekly shipments and flagging the riskiest **5%** (roughly **80 orders per week**), our model captures approximately **30% of all late deliveries**—nearly **6x the lift** of random selection—allowing Customer Experience to proactively send delay notices and courtesy shipping credits before the promised date passes.

---

## 1. Install

This repository is designed to run cleanly from a fresh clone in an isolated Python virtual environment.

### Prerequisites
- Python 3.10 or higher
- Access to the course PostgreSQL database (`BAN5003`) containing the `olist` schema

### Step-by-Step Environment Setup

1. **Clone the repository and enter the project directory:**
   ```bash
   git clone [https://github.com/tejsai123/BAN5003-Project-Repository.git](https://github.com/tejsai123/BAN5003-Project-Repository.git)
   cd BAN5003-Project-Repository
   ```

2. **Create and activate a virtual environment (`venv`):**
   ```bash
   python -m venv venv
   ```
   - **Windows (Command Prompt / PowerShell):**
     ```bash
     venv\Scripts\activate
     ```
   - **macOS / Linux:**
     ```bash
     source venv/bin/activate
     ```

3. **Install pinned dependencies:**
   ```bash
   pip install --upgrade pip
   pip install -r requirements.txt
   ```

4. **Configure database credentials:**
   Create a `.env` file in the root directory of the repository (this file is listed in `.gitignore` and must never be committed) using the template below:
   ```env
   DB_HOST=localhost
   DB_PORT=5432
   DB_NAME=BAN5003
   DB_USER=postgres
   DB_PASSWORD=your_postgres_password
   ```

---

## 2. Data Load

All database extraction queries are stored as standalone `.sql` files in `sql/` and run directly against the PostgreSQL `olist` schema without modification. No SQL queries are hardcoded inside Python strings.

### SQL Pull Descriptions & Expected Row Counts

| SQL File | Source Tables (`olist` schema) | Purpose & Filtering Logic | Expected Row Count |
| :--- | :--- | :--- | :--- |
| `sql/01_base_orders.sql` | `orders`, `customers` | Validates the base order population: `order_status = 'delivered'`, non-null carrier handoff and customer delivery timestamps, and purchase dates from `2017-01-01` through `2018-08-31` (excludes 2016 due to sparse volume of 329 orders). | **96,202** total orders (**6,530** late; **6.8%**) |
| `sql/02_full_orders_extract.sql` | `orders`, `customers`, `order_items`, `sellers`, `products` | Pulls the full modeling dataset at the `order_id` grain. Aggregates multi-item and multi-seller orders (`1,272` multi-seller orders use `MAX(shipping_limit_date)`), computes `is_same_state`, sums price/freight/weight, and labels missing categories (`1,390` orders) as `'unknown'`. | **96,202** raw extracted rows (**96,018** after dropping **184** invalid timestamps) |
| `sql/03_review_impact.sql` | `orders`, `order_reviews` | Deduplicates `order_reviews` to keep only the most recent review per order (`547` orders have multiple reviews; `643` have none) and calculates 1- and 2-star review rates for late vs. on-time deliveries. **Never used as a model input.** | **95,559** orders with reviews (**61%** vs. **9%** low-star rate) |

### How to Run the SQL Pulls
You do **not** need to manually export CSVs from DBeaver before running the Python pipeline. When `src/run_pipeline.py` executes:
1. It reads `sql/01_base_orders.sql`, `sql/02_full_orders_extract.sql`, and `sql/03_review_impact.sql` via `pathlib.Path`.
2. It executes each query against PostgreSQL using `psycopg2` and credentials from `.env`.
3. It caches the raw extracted tables locally into `data/orders_extracted.csv` and `data/review_impact.csv` (gitignored so large raw files are not pushed to GitHub).

*(Optional)* If running offline after an initial database pull has already cached the CSVs in `data/`, set `USE_LOCAL_CSV=true` in your `.env` file to load directly from `data/`.

---

## 3. Run the Analysis

All stochastic operations—including model solvers and data transformations—are locked with `np.random.seed(42)` and `random_state=42` to guarantee deterministic, identical outputs across machines.

### Execution Order

Run the complete end-to-end analytical pipeline from the repository root:

```bash
python src/run_pipeline.py
```

*(If using the Jupyter notebook version `notebooks/01_late_delivery_analysis.ipynb`, open Jupyter Lab/Notebook and select **Kernel → Restart & Run All** so every cell executes sequentially from a clean state.)*

### Pipeline Stages Executed Automatically
1. **Data Extraction & Verification:** Executes the three `.sql` files and prints base population verification counts (`96,202` orders).
2. **Data Cleaning & Imputation:**
   - Drops **184** orders with impossible timestamps (`165` where `order_delivered_carrier_date < order_purchase_timestamp` and `19` where `order_delivered_carrier_date > order_delivered_customer_date`), leaving **96,018** valid orders.
   - Imputes **16** missing product weights using the category median (`primary_category`).
3. **Leakage-Free Feature Engineering:** Constructs features strictly from timestamps and attributes known on or before `order_delivered_carrier_date`:
   - `days_purchase_to_handoff`, `days_past_shipping_limit`, `days_left_until_promise`
   - `is_same_state`, `customer_state`, `seller_state`
   - `item_count`, `seller_count`, `total_price`, `total_freight`, `total_weight_g`
4. **Chronological Split (70% / 15% / 15%):** Sorts orders by `order_purchase_timestamp` rather than splitting randomly, preventing temporal leakage across shifting monthly late rates (which range from `1.2%` in June 2018 to `19.0%` in March 2018):
   - **Train (oldest 70%):** ~67,212 orders
   - **Validation (next 15%):** ~14,403 orders
   - **Test (newest 15%, touched once):** ~14,403 orders
5. **Model Training & Selection:** Fits an interpretable **Logistic Regression** baseline (`random_state=42`) and a **HistGradientBoostingClassifier** challenger (`random_state=42`), selecting the champion based on **Precision@Top-5%** on the validation split before scoring the held-out test set once.
6. **Artifact Generation:** Exports summary tables, the sample Monday call list, and high-resolution charts to `outputs/`.

---

## 4. Where Results Live

Every statistic, evaluation metric, visual chart, and AI communication artifact referenced in our Stage 3 presentation maps directly to a committed file in `outputs/` or `ai/prompts/`:

| Write-Up / Presentation Finding | Generated Output File | Exact Code / SQL Origin |
| :--- | :--- | :--- |
| **Base order population** (`96,202` delivered orders; `6,530` late = `6.8%`) | Console output (`Base query check`) | `sql/01_base_orders.sql` called in `src/run_pipeline.py` (`main()`) |
| **Clean modeling sample** (`96,018` orders after dropping `184` bad timestamps) | Console output (`Clean rows: 96018`) | `src/run_pipeline.py` (`main()`, timestamp validation mask) |
| **Customer review penalty** (`61%` 1–2 star rate when late vs. `9%` on time) | `outputs/review_impact_summary.csv` & `outputs/chart_review_impact.png` | `sql/03_review_impact.sql` & `src/run_pipeline.py` (Chart 1) |
| **Model comparison & test performance** (Validation & Test Precision@5%, Recall@5%, Lift) | `outputs/model_metrics.csv` | `src/run_pipeline.py` (`precision_recall_at_top_k()`) |
| **Primary operational drivers of late risk** (standardized log-odds coefficients) | `outputs/chart_feature_drivers.png` | `src/run_pipeline.py` (Chart 2, `LogisticRegression.coef_`) |
| **Actionable Monday CX outreach list** (top 5% highest-risk orders from final week) | `outputs/sample_weekly_call_list.csv` | `src/run_pipeline.py` (Step 5 call list export) |
| **Proactive customer delay email templates** (structured prompt, raw Claude output, & team edits) | `ai/prompts/2026-11-29_outreach_templates.md` | Downstream LLM drafting template (Claude 3.5 Sonnet, run `2026-11-29`) |
