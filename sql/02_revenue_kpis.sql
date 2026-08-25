-- Monthly delivered GMV, orders, AOV and prior-period comparisons.
WITH monthly AS (
       SELECT strftime('%Y-%m', order_purchase_timestamp) month,
              COUNT(*) orders,
              ROUND(SUM(order_total_value), 2) gmv,
              ROUND(SUM(items_price_total), 2) product_sales,
              ROUND(SUM(freight_value_total), 2) freight
       FROM master_orders
       WHERE order_status = 'delivered'
       GROUP BY 1
),
calc AS (
       SELECT *,
              LAG(gmv) OVER (
                     ORDER BY month
              ) prior_month_gmv,
              LAG(gmv, 12) OVER (
                     ORDER BY month
              ) prior_year_gmv
       FROM monthly
)
SELECT month,
       orders,
       gmv,
       product_sales,
       freight,
       ROUND(gmv * 1.0 / orders, 2) aov,
       ROUND(
              100.0 *(gmv - prior_month_gmv) / NULLIF(prior_month_gmv, 0),
              2
       ) mom_gmv_pct,
       ROUND(
              100.0 *(gmv - prior_year_gmv) / NULLIF(prior_year_gmv, 0),
              2
       ) yoy_gmv_pct,
       ROUND(
              SUM(gmv) OVER (
                     ORDER BY month ROWS BETWEEN 2 PRECEDING AND CURRENT ROW
              ),
              2
       ) rolling_3m_gmv
FROM calc
ORDER BY month;