# Power BI data mart and dashboard specification

Import the CSVs in `powerbi/` as a star schema. `fact_orders` is one row per order; `fact_order_items` is one row per order line; `dim_customer`, `dim_product`, and `dim_seller` contain their named entity keys and reporting attributes. `fact_revenue_opportunities` is category-state grain; `fact_scenarios` is one row per assumption. `fact_forecasts` holds 28 backtest days (with `actual` populated) plus 28 future days (with `actual` blank), separated by `period_type`. Create `dim_date` in Power BI covering 2016-09-01 to 2018-12-31 and relate it to both `fact_orders` and `fact_forecasts`.

`fact_customer_segments` is keyed on `customer_unique_id` and is unique on that key, while `dim_customer[customer_unique_id]` is not (99,441 rows, 96,096 distinct). The relationship therefore runs from `fact_customer_segments` to `dim_customer`, not the reverse. `fact_revenue_opportunities` and `fact_scenarios` stay disconnected.

`dim_date.csv` (852 rows, 2016-09-01 to 2018-12-31) ships as a file for tools without a calculated-table language; in Power BI, prefer the DAX `CALENDAR` version.

Step-by-step build instructions, including all DAX and expected values for verification, are in `POWER_BI_GUIDE.md`. The Tableau Public equivalent is `tableau/TABLEAU_GUIDE.md`, which reads the same CSVs.

Key measures: GMV = SUM(fact_orders[order_total_value]); Product Sales = SUM(fact_orders[items_price_total]); Freight = SUM(fact_orders[freight_value_total]); Orders = DISTINCTCOUNT(fact_orders[order_id]); AOV = DIVIDE([GMV],[Orders]); delivered filters are required for operational/revenue reporting. Payment value is intentionally not included as a GMV replacement.

Dashboard: (1) Executive Overview: KPI cards, monthly GMV, repeat rate. (2) Revenue Intelligence: trend, category/state contribution, AOV and growth. (3) Customer Intelligence: RFM segment, concentration and cohort retention. (4) Forecasting: actual/forecast/interval/error plus category forecast only where volume supports it. (5) Revenue Opportunities: score matrix, geography, segment opportunities and clearly-labelled scenario simulations. Use a small KPI header, one primary visual and supporting breakdowns per page; avoid clutter.
