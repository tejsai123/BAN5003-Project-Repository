WITH item_agg AS (
    SELECT 
        oi.order_id,
        COUNT(oi.order_item_id) AS item_count,
        COUNT(DISTINCT oi.seller_id) AS seller_count,
        MAX(oi.shipping_limit_date) AS latest_shipping_limit_date,
        MIN(s.seller_state) AS seller_state,
        SUM(oi.price) AS total_price,
        SUM(oi.freight_value) AS total_freight,
        SUM(p.product_weight_g) AS total_weight_g,
        MIN(COALESCE(p.product_category_name, 'unknown')) AS primary_category
    FROM olist.order_items oi
    JOIN olist.sellers s ON oi.seller_id = s.seller_id
    JOIN olist.products p ON oi.product_id = p.product_id
    GROUP BY oi.order_id
)
SELECT 
    o.order_id,
    o.order_purchase_timestamp,
    o.order_delivered_carrier_date,
    o.order_estimated_delivery_date,
    o.order_delivered_customer_date,
    CASE 
        WHEN o.order_delivered_customer_date::date > o.order_estimated_delivery_date::date THEN 1 
        ELSE 0 
    END AS is_late,
    c.customer_state,
    ia.seller_state,
    CASE WHEN c.customer_state = ia.seller_state THEN 1 ELSE 0 END AS is_same_state,
    ia.item_count,
    ia.seller_count,
    ia.latest_shipping_limit_date,
    ia.total_price,
    ia.total_freight,
    ia.total_weight_g,
    ia.primary_category
FROM olist.orders o
JOIN olist.customers c ON o.customer_id = c.customer_id
JOIN item_agg ia ON o.order_id = ia.order_id
WHERE o.order_status = 'delivered'
  AND o.order_delivered_carrier_date IS NOT NULL
  AND o.order_delivered_customer_date IS NOT NULL
  AND o.order_purchase_timestamp >= '2017-01-01'
  AND o.order_purchase_timestamp < '2018-09-01'
ORDER BY o.order_purchase_timestamp ASC;
