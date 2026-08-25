# Metric definitions

All revenue metrics use `order_purchase_timestamp` for their reporting period and include only `order_status = 'delivered'` unless explicitly stated otherwise. Values are BRL as supplied by Olist.

| Metric | Definition |
|---|---|
| Orders | Count of distinct `order_id`; status filter must be stated. |
| Delivered orders | Distinct orders whose status is `delivered`. |
| Product sales value | Sum of line-item `price`; excludes freight. |
| Freight value | Sum of line-item `freight_value`. |
| Order GMV / order total value | Product sales plus freight, summed at item grain once per line. Not profit or net revenue. |
| Payment value | Sum of `payment_value`; a separate payment-settlement measure, not interchangeable with GMV. |
| AOV | GMV divided by delivered orders. |
| Revenue growth | `(current period GMV / prior comparable period GMV) - 1`; null when prior period is zero/missing. |
| Customer revenue | Delivered GMV summed over all orders for a `customer_unique_id`. |
| Repeat customer | A unique customer with at least two delivered orders. |
| New customer | A unique customer whose first delivered purchase falls in the reporting period. |
| CLV proxy | Historical delivered GMV per `customer_unique_id`; it is not predicted lifetime value. |
| Late delivery rate | Delivered orders with customer delivery after estimated date divided by delivered orders with both dates. |
| Average delivery time | Mean purchase-to-customer-delivery days for delivered orders with non-negative duration. |
| Review score | Mean 1–5 latest review score among orders with a review. |
| Negative review rate | Reviewed orders with score <= 2 divided by reviewed orders. |

No metric in this project is labelled profit: costs, margins, refunds, inventory, and controlled price experiments are unavailable.
