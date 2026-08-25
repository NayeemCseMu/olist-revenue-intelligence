WITH delivered AS (
    SELECT *,
        julianday(order_delivered_customer_date) - julianday(order_purchase_timestamp) delivery_days,
        julianday(order_delivered_carrier_date) - julianday(order_approved_at) shipping_days
    FROM master_orders
    WHERE order_status = 'delivered'
)
SELECT customer_state,
    COUNT(*) delivered_orders,
    ROUND(
        AVG(
            CASE
                WHEN delivery_days >= 0 THEN delivery_days
            END
        ),
        2
    ) avg_delivery_days,
    ROUND(
        100.0 * AVG(
            CASE
                WHEN order_delivered_customer_date IS NOT NULL
                AND order_estimated_delivery_date IS NOT NULL THEN CASE
                    WHEN order_delivered_customer_date > order_estimated_delivery_date THEN 1.0
                    ELSE 0
                END
            END
        ),
        2
    ) late_delivery_rate_pct,
    ROUND(AVG(review_score), 2) avg_review_score,
    ROUND(
        100.0 * AVG(
            CASE
                WHEN review_score <= 2 THEN 1.0
                ELSE 0
            END
        ),
        2
    ) negative_review_rate_pct,
    ROUND(
        100.0 * SUM(freight_value_total) / NULLIF(SUM(order_total_value), 0),
        2
    ) freight_burden_pct
FROM delivered
GROUP BY 1
ORDER BY delivered_orders DESC;