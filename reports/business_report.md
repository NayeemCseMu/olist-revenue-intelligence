# Olist Revenue Intelligence and Optimization Report

## Executive summary

Delivered-order GMV is BRL 15.42m across 96,478 delivered orders, with AOV BRL 159.83. Management should use the opportunity framework to prioritize category-state combinations with high contribution, order volume, AOV, review quality and delivery/freight headroom, while treating scenarios as assumptions rather than causal forecasts.

## Business problem and data

This project assesses drivers of order value and revenue, customer/product/geographic opportunity, demand forecasting and uncertainty using the nine Olist relational datasets. The analysis is purchase-date based and uses delivered product sales for forecasting; GMV is product sales plus freight.

## Preparation and quality

Existing cleaning was preserved. Validation found no duplicate order/item keys, orphan relationships, negative item prices/freight, or delivery/approval-before-purchase records. It found 1,359 carrier-before-approval timestamp sequences (negative shipping feature), 7,827 late deliveries, 380 payment/GMV reconciliation differences, 9 zero payments, and 547 multi-review orders. See `docs/data_quality.md`.

## Metrics, analysis, and recommendations

Metric definitions are in `docs/metric_definitions.md`; reproducible SQL results are in `outputs/sql_results/`. Do not use payment value as GMV and do not call any measure profit. Prioritize high-scoring category-state opportunities, diagnose late-delivery and freight burden where reviews weaken, and use RFM segments for retention before broad acquisition spend. Scenario outputs quantify arithmetic AOV/order-volume changes only; they are not causal predictions.

## Forecasting and limitations

The benchmark of naive, seasonal-naive, Holt-Winters, SARIMA, and leakage-safe gradient-boosting lag regression has been run, evaluated with rolling 28-day origins using MAE, RMSE, WAPE and sMAPE. SARIMA(1,1,1)x(1,0,1,7) was selected on lowest mean validation WAPE (25.80%), narrowly ahead of Holt-Winters (26.15%). On the untouched 28-day test window it achieved WAPE 27.72% and MAE BRL 7,870. Treat the 28-day forward forecast as aggregate planning input with a stated 90% empirical interval, not as a daily commitment; see `docs/forecasting_results.md`. The data has no costs, margin, inventory, marketing exposure, returns economics, or controlled pricing variation; therefore it cannot estimate profit, elasticity, or causal uplift.

## Future work

Assess category/state forecast volume thresholds before forecasting below national level, quantify the freight-reduction scenario properly (it is currently a placeholder row with zero incremental GMV), and build the five documented Power BI pages using `powerbi/POWER_BI_GUIDE.md`.
