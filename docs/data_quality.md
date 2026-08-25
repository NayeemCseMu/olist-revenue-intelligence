# Data quality validation

Validation is read-only: no observations were removed or clipped. The full machine-readable audit is `outputs/tables/data_quality_report.csv`.

## Results

| check_name                                |   affected_rows | severity   | business_implication                                                                              |
|:------------------------------------------|----------------:|:-----------|:--------------------------------------------------------------------------------------------------|
| delivery_after_estimate                   |            7827 | info       | These are genuine late-delivery outcomes, not invalid records.                                    |
| extreme_item_price_outliers_3iqr          |            4074 | info       | Skewed ticket values can influence means and forecasts.                                           |
| null_approved_dates                       |             160 | info       | Expected for non-completed order states.                                                          |
| null_delivery_dates                       |            2965 | info       | Expected for non-delivered order states.                                                          |
| orders_with_multiple_reviews              |             547 | info       | Master table intentionally uses latest answered review.                                           |
| carrier_before_approval_negative_shipping |            1359 | warning    | Creates negative shipping_time_days; exclude only from duration aggregates and retain audit flag. |
| negative_or_zero_payment                  |               9 | warning    | Zero values may be edge-case payment records; retain them.                                        |
| payment_order_reconciliation_over_0_01    |             380 | warning    | Differences may reflect vouchers/rounding; do not interchange payment and GMV.                    |

## Timestamp correction policy

`carrier_before_approval_negative_shipping` is a timestamp sequencing anomaly. The project preserves all affected orders and leaves the original notebook unchanged. Downstream shipping-duration metrics exclude only negative durations and disclose this rule; revenue and order counts retain these orders. Delivery after estimated date is a business outcome (late delivery), not an error.

## Reconciliation policy

GMV is calculated from order items (price plus freight), while payment value remains a separate payment metric. Differences are retained and reported because vouchers, rounding, and multi-payment behavior can produce valid non-equality.
