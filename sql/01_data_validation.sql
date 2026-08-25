-- Active: 1786640093255@@127.0.0.1@3306
-- Read-only validation queries for SQLite. Results are designed to be exported by src/validation.py.
WITH checks(check_name, affected_rows) AS (
    SELECT 'orders_duplicate_order_id',
        COUNT(*)
    FROM (
            SELECT order_id
            FROM orders
            GROUP BY 1
            HAVING COUNT(*) > 1
        )
    UNION ALL
    SELECT 'customers_duplicate_customer_id',
        COUNT(*)
    FROM (
            SELECT customer_id
            FROM customers
            GROUP BY 1
            HAVING COUNT(*) > 1
        )
    UNION ALL
    SELECT 'order_items_duplicate_order_item_key',
        COUNT(*)
    FROM (
            SELECT order_id,
                order_item_id
            FROM order_items
            GROUP BY 1,
                2
            HAVING COUNT(*) > 1
        )
    UNION ALL
    SELECT 'orphan_order_items',
        COUNT(*)
    FROM order_items i
        LEFT JOIN orders o USING(order_id)
    WHERE o.order_id IS NULL
    UNION ALL
    SELECT 'orphan_payments',
        COUNT(*)
    FROM payments p
        LEFT JOIN orders o USING(order_id)
    WHERE o.order_id IS NULL
    UNION ALL
    SELECT 'orphan_reviews',
        COUNT(*)
    FROM reviews r
        LEFT JOIN orders o USING(order_id)
    WHERE o.order_id IS NULL
    UNION ALL
    SELECT 'orphan_products',
        COUNT(*)
    FROM order_items i
        LEFT JOIN products p USING(product_id)
    WHERE p.product_id IS NULL
    UNION ALL
    SELECT 'orphan_sellers',
        COUNT(*)
    FROM order_items i
        LEFT JOIN sellers s USING(seller_id)
    WHERE s.seller_id IS NULL
    UNION ALL
    SELECT 'negative_or_zero_item_price',
        COUNT(*)
    FROM order_items
    WHERE price <= 0
    UNION ALL
    SELECT 'negative_freight',
        COUNT(*)
    FROM order_items
    WHERE freight_value < 0
    UNION ALL
    SELECT 'negative_or_zero_payment',
        COUNT(*)
    FROM payments
    WHERE payment_value <= 0
    UNION ALL
    SELECT 'delivery_before_purchase',
        COUNT(*)
    FROM orders
    WHERE order_delivered_customer_date < order_purchase_timestamp
    UNION ALL
    SELECT 'approval_before_purchase',
        COUNT(*)
    FROM orders
    WHERE order_approved_at < order_purchase_timestamp
    UNION ALL
    SELECT 'carrier_before_approval',
        COUNT(*)
    FROM orders
    WHERE order_delivered_carrier_date < order_approved_at
    UNION ALL
    SELECT 'delivery_after_estimate',
        COUNT(*)
    FROM orders
    WHERE order_delivered_customer_date > order_estimated_delivery_date
)
SELECT *
FROM checks
ORDER BY check_name;