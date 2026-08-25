# Project audit

## Current structure

The project contains a single source notebook, `analysis.ipynb`, the nine Olist source CSV files in `data/`, cleaned CSV exports in `data/cleaned/`, and a SQLite analytical copy at `data/olist.db`. There was no existing `src/`, `sql/`, Power BI layer, report, dependency manifest, or Git repository metadata at audit time.

## Existing analytical assets

`analysis.ipynb` has already loaded, profiled, cleaned, joined, engineered, explored, exported, and loaded into SQLite the Olist data. It should remain the provenance source for its cleaned exports. It creates two derived analytical tables: `order_items_full` and `master_orders`.

## Dataset and table inventory

| Table | Rows | Grain |
|---|---:|---|
| orders | 99,441 | one order |
| customers | 99,441 | one customer record / order customer ID |
| order_items | 112,650 | one order line (`order_id`, `order_item_id`) |
| payments | 103,886 | one payment method/installment sequence per order |
| reviews | 104,719 | one submitted review (some orders have more than one) |
| products | 32,951 | one product |
| sellers | 3,095 | one seller |
| geolocation | 19,010 | one cleaned zip-prefix location |
| order_items_full | 112,650 | enriched order line |
| master_orders | 99,441 | one order, with item/payment aggregates and latest review |

The source folder also contains the nine raw Olist CSVs plus category translation (the ninth business dataset is the translation mapping).

## Relationships

`orders.customer_id -> customers.customer_id`; `order_items.order_id`, `payments.order_id`, and `reviews.order_id` relate to orders; `order_items.product_id -> products.product_id` and `order_items.seller_id -> sellers.seller_id`. Customer and seller zip prefixes relate to the aggregated geolocation zip prefix. `master_orders` is an order-level denormalization; it must not be joined to detail payments/items without aggregation because doing so multiplies values.

## Existing features and EDA

`master_orders` includes item/payment aggregates, timing (approval, shipping, delivery, lateness), purchase calendar fields, freight ratio, order total, average item price, review flags/response time, and seller/customer state indicator. EDA covers order/status trends, delivery, review/delivery association, payments/categories, customer-state volume, and numeric correlations. Cleaned CSVs and all ten tables are exported to SQLite.

## Data-quality risks

* `shipping_time_days` is negative for 1,359 rows because carrier handoff precedes recorded approval; this is a source timestamp anomaly, not a value to clip silently.
* `reviews` is not one row per order; `master_orders` retains the latest answer timestamp review.
* Payment totals may differ from item plus freight totals due to vouchers, installments, rounding, and payment records; reconciliation must use a tolerance and retain exceptions.
* Non-delivered statuses legitimately lack operational dates and should never be treated as missing-at-random.
* Master-table `payment_type` is a representative value for multi-method payments, not an exclusive order payment method.

## Recommended next steps

Run the new validation layer before analysis; use delivered order GMV or delivered product sales consistently for operational/revenue reporting; build customer features by `customer_unique_id`; train only on completed historical dates, with rolling-origin validation; and publish a star-schema Power BI mart rather than connecting reports to raw denormalized tables.
