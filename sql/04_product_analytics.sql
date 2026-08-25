WITH category_month AS (
       SELECT strftime('%Y-%m', m.order_purchase_timestamp) month,
              i.product_category_name_english category,
              SUM(i.price + i.freight_value) gmv,
              COUNT(DISTINCT i.order_id) orders
       FROM order_items_full i
              JOIN master_orders m USING(order_id)
       WHERE m.order_status = 'delivered'
       GROUP BY 1,
              2
),
ranked AS (
       SELECT *,
              LAG(gmv) OVER(
                     PARTITION BY category
                     ORDER BY month
              ) prior_gmv,
              RANK() OVER(
                     PARTITION BY month
                     ORDER BY gmv DESC
              ) monthly_gmv_rank
       FROM category_month
)
SELECT month,
       category,
       ROUND(gmv, 2) gmv,
       orders,
       ROUND(gmv / orders, 2) category_aov,
       ROUND(100.0 *(gmv - prior_gmv) / NULLIF(prior_gmv, 0), 2) mom_gmv_pct,
       monthly_gmv_rank
FROM ranked
ORDER BY month,
       monthly_gmv_rank;