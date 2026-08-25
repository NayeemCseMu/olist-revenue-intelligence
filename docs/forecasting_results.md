# Forecasting results

## Scope

Target: daily delivered product sales value (line-item price, excluding freight), indexed by purchase date. The eligible history is 2016-09-15 to 2018-07-31. The source's final 29 purchase dates are excluded for right-censoring; see `forecasting_methodology.md`.

## Split and validation

The final chronological test is 2018-07-04 to 2018-07-31 (28 days). Three rolling 28-day validation folds ending before the test were used for selection. The future horizon is 28 days: 2018-08-01 to 2018-08-28.

## Model selection

Ranked by mean rolling-validation WAPE, then MAE. Source: `outputs/tables/forecast_model_comparison.csv`.

| Model | Validation MAE | Validation RMSE | Validation WAPE | Validation sMAPE |
|---|---:|---:|---:|---:|
| SARIMA(1,1,1)x(1,0,1,7) | 7,679.70 | 9,209.15 | 25.80% | 24.31% |
| Holt-Winters | 7,804.60 | 9,342.50 | 26.15% | 24.62% |
| Seasonal naive | 8,581.98 | 10,429.72 | 28.73% | 27.72% |
| Histogram gradient boosting with lags | 8,782.65 | 10,673.68 | 29.78% | 27.79% |
| Naive | 11,328.38 | 13,030.28 | 37.69% | 34.27% |

**SARIMA(1,1,1)x(1,0,1,7) is selected**: it has the lowest mean validation WAPE and MAE. Its margin over Holt-Winters is narrow (0.35 WAPE points), so the two should be treated as near-equivalent candidates rather than a decisive win; Holt-Winters remains the interpretable fallback if SARIMA fitting becomes unstable on refreshed data.

Fold-level results (`outputs/tables/forecast_fold_metrics.csv`) show the ranking is driven by a single hard period. Every model degrades sharply on fold 2 (validation 2018-05-09 to 2018-06-05, SARIMA WAPE 47.06%) and performs well on folds 1 and 3 (13.54% and 16.79%). That fold dominates the mean. Its window overlaps the May 2018 Brazilian trucker strike, which is a plausible but unverified explanation — this project has no external event data to confirm it. Model choice here is therefore a statement about average behaviour across a volatile window, not about steady-state accuracy.

## Test performance

On the untouched 28-day test window (2018-07-04 to 2018-07-31) the selected model achieved:

| Metric | Value |
|---|---:|
| MAE | 7,870.49 |
| RMSE | 8,772.91 |
| WAPE | 27.72% |
| sMAPE | 30.73% |

Test WAPE (27.72%) is close to validation WAPE (25.80%), so the selection generalized without a large drop. Even so, a ~28% weekly-scale error means the forecast is appropriate for aggregate planning and monitoring, not for daily operational commitments. sMAPE is higher than WAPE because low-value days are penalized proportionally more.

`outputs/forecasts/future_28_day_forecast.csv` contains point forecasts plus 90% empirical residual intervals; `outputs/forecasts/holdout_backtest.csv` contains the test-window actual-versus-forecast comparison. The interval is built from rolling-validation residuals, so it measures historical uncertainty and does not guarantee coverage.

## Power BI next step

`powerbi/fact_forecasts.csv` contains both the holdout backtest rows (with `actual` populated) and the 28 future rows (with `actual` blank), distinguished by the `period_type` column. Plot actual/forecast/interval, show test WAPE prominently, and label all future values as forecast rather than realized revenue.
