WITH latest_reviews AS (
    SELECT DISTINCT ON (order_id)
        order_id,
        review_score
    FROM olist.order_reviews
    ORDER BY order_id, review_creation_date DESC
)
SELECT 
    CASE 
        WHEN o.order_delivered_customer_date::date > o.order_estimated_delivery_date::date THEN 1 
        ELSE 0 
    END AS is_late,
    COUNT(*) AS orders_with_reviews,
    SUM(CASE WHEN lr.review_score IN (1, 2) THEN 1 ELSE 0 END) AS low_star_count,
    ROUND(100.0 * SUM(CASE WHEN lr.review_score IN (1, 2) THEN 1 ELSE 0 END) / COUNT(*), 2) AS low_star_pct
FROM olist.orders o
JOIN latest_reviews lr ON o.order_id = lr.order_id
WHERE o.order_status = 'delivered'
  AND o.order_delivered_carrier_date IS NOT NULL
  AND o.order_delivered_customer_date IS NOT NULL
  AND o.order_purchase_timestamp >= '2017-01-01'
  AND o.order_purchase_timestamp < '2018-09-01'
GROUP BY 1;
