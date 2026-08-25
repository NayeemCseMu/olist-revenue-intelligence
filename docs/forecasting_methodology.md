# Forecasting methodology

## Target and time index

The target is **daily delivered product sales value**: the sum of `order_items.price` for orders whose final status is `delivered`, assigned to `orders.order_purchase_timestamp` date. Freight is deliberately excluded, because this is the product-sales target defined in `docs/metric_definitions.md`; it is not GMV or payment value. A separate weekly sum is retained as a reporting view, not mixed into the daily model.

The daily series spans every calendar day through **2018-07-31**. The source contains delivered purchases through 2018-08-29, but its final 29 purchase dates are right-censored: late purchases have insufficient time to receive a delivered status before the extract ends (the final day contains only BRL 1.5k versus BRL 798k across the preceding 28 days). Those days are excluded from the modeling target, not altered in the source notebook or database. Missing dates *inside* the eligible interval are explicit zero-sales days, not missing observations.

## Leakage controls and evaluation

Lag 1/7/14/28 and rolling 7/14/28 means plus 28-day standard deviation are shifted by one day. Thus a row dated *t* uses data no newer than *t-1*. Calendar features are deterministic. The final 28 days are an untouched chronological test set. Three rolling 28-day validation origins, all before that test window, rank models by mean WAPE then MAE.

The models are naive, 7-day seasonal naive, additive Holt-Winters, SARIMA(1,1,1)x(1,0,1,7), and histogram gradient boosting with recursive lag features. LightGBM and XGBoost are unavailable in this environment, so the latter is a documented scikit-learn fallback rather than a claim that an unavailable library was used.

Prediction bands are 90% empirical residual intervals from the selected model's rolling validation folds. They express historical forecast uncertainty, not guaranteed bounds or causal outcomes.
