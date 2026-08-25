WITH delivered AS (
  SELECT review_score,
    julianday(order_delivered_customer_date) - julianday(order_purchase_timestamp) delivery_days,
    CASE
      WHEN order_delivered_customer_date IS NULL THEN 'missing_customer_delivery'
      WHEN order_estimated_delivery_date IS NULL THEN 'missing_estimate'
      WHEN order_delivered_customer_date > order_estimated_delivery_date THEN 'late'
      WHEN order_delivered_customer_date IS NOT NULL THEN 'on_time'
    END delivery_status
  FROM master_orders
  WHERE order_status = 'delivered'
)
SELECT delivery_status,
  COUNT(*) delivered_orders,
  ROUND(
    AVG(
      CASE
        WHEN delivery_days >= 0 THEN delivery_days
      END
    ),
    2
  ) avg_delivery_days,
  ROUND(AVG(review_score), 2) avg_review_score,
  ROUND(
    100.0 * AVG(
      CASE
        WHEN review_score <= 2 THEN 1.0
        ELSE 0
      END
    ),
    2
  ) negative_review_rate_pct
FROM delivered
GROUP BY delivery_status
ORDER BY delivery_status;