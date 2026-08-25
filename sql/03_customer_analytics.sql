WITH delivered AS (
       SELECT customer_unique_id,
              order_id,
              order_purchase_timestamp,
              order_total_value,
              ROW_NUMBER() OVER(
                     PARTITION BY customer_unique_id
                     ORDER BY order_purchase_timestamp
              ) purchase_number
       FROM master_orders
       WHERE order_status = 'delivered'
),
customer AS (
       SELECT customer_unique_id,
              MIN(order_purchase_timestamp) first_purchase,
              COUNT(*) delivered_orders,
              ROUND(SUM(order_total_value), 2) customer_gmv,
              ROUND(AVG(order_total_value), 2) customer_aov
       FROM delivered
       GROUP BY 1
)
SELECT *,
       CASE
              WHEN delivered_orders >= 2 THEN 'repeat'
              ELSE 'one-time'
       END customer_type,
       ROUND(100.0 * customer_gmv / SUM(customer_gmv) OVER(), 4) gmv_contribution_pct,
       DENSE_RANK() OVER(
              ORDER BY customer_gmv DESC
       ) customer_gmv_rank
FROM customer
ORDER BY customer_gmv DESC;