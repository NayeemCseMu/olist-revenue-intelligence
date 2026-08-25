WITH base AS (
       SELECT customer_unique_id,
              strftime (
                     '%Y-%m',
                     order_purchase_timestamp
              ) purchase_month,
              MIN(
                     strftime (
                            '%Y-%m',
                            order_purchase_timestamp
                     )
              ) OVER (
                     PARTITION BY customer_unique_id
              ) cohort_month
       FROM master_orders
       WHERE order_status = 'delivered'
),
cohort AS (
       SELECT cohort_month,
              purchase_month,
              (
                     CAST(
                            strftime ('%Y', purchase_month) AS INTEGER
                     ) - CAST(
                            strftime ('%Y', cohort_month) AS INTEGER
                     )
              ) * 12 + CAST(
                     strftime ('%m', purchase_month) AS INTEGER
              ) - CAST(
                     strftime ('%m', cohort_month) AS INTEGER
              ) period_number,
              COUNT(DISTINCT customer_unique_id) customers
       FROM base
       GROUP BY 1,
              2,
              3
)
SELECT cohort_month,
       purchase_month,
       period_number,
       customers,
       ROUND(
              100.0 * customers / MAX(
                     CASE
                            WHEN period_number = 0 THEN customers
                     END
              ) OVER (
                     PARTITION BY cohort_month
              ),
              2
       ) retention_pct
FROM cohort
ORDER BY cohort_month,
       period_number;

       