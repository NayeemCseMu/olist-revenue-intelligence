WITH product_rollup AS (
       SELECT i.product_id,
              COALESCE(i.product_category_name_english, 'unknown') category,
              COUNT(DISTINCT i.order_id) delivered_orders,
              SUM(i.price) product_sales,
              SUM(i.freight_value) freight,
              SUM(i.price + i.freight_value) gmv
       FROM order_items_full i
              JOIN orders o USING(order_id)
       WHERE o.order_status = 'delivered'
       GROUP BY 1,
              2
),
ranked AS (
       SELECT *,
              ROUND(gmv / delivered_orders, 2) product_aov,
              RANK() OVER (
                     ORDER BY gmv DESC
              ) product_gmv_rank,
              ROUND(100.0 * gmv / SUM(gmv) OVER (), 5) gmv_contribution_pct
       FROM product_rollup
)
SELECT *,
       CASE
              WHEN delivered_orders <= 5
              AND product_aov >= 500 THEN 1
              ELSE 0
       END low_volume_high_value_flag
FROM ranked
ORDER BY product_gmv_rank;