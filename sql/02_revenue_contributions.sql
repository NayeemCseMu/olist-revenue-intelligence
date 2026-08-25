-- Contribution analyses. Payment contribution is payment value, never GMV.
WITH product_state AS (
       SELECT 'category_gmv' analysis,
              COALESCE(i.product_category_name_english, 'unknown') dimension_value,
              SUM(i.price + i.freight_value) metric_value
       FROM order_items_full i
              JOIN orders o USING(order_id)
       WHERE o.order_status = 'delivered'
       GROUP BY 1,
              2
       UNION ALL
       SELECT 'state_gmv',
              m.customer_state,
              SUM(m.order_total_value)
       FROM master_orders m
       WHERE m.order_status = 'delivered'
       GROUP BY 1,
              2
       UNION ALL
       SELECT 'payment_method_value',
              p.payment_type,
              SUM(p.payment_value)
       FROM payments p
       GROUP BY 1,
              2
)
SELECT analysis,
       dimension_value,
       ROUND(metric_value, 2) metric_value,
       ROUND(
              100.0 * metric_value / SUM(metric_value) OVER (PARTITION BY analysis),
              4
       ) contribution_pct,
       DENSE_RANK() OVER (
              PARTITION BY analysis
              ORDER BY metric_value DESC
       ) contribution_rank
FROM product_state
ORDER BY analysis,
       contribution_rank;