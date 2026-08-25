"""Validate Olist cleaned exports without changing source observations."""
from __future__ import annotations
import sqlite3
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "data" / "olist.db"
OUT = ROOT / "outputs" / "tables" / "data_quality_report.csv"
DOC = ROOT / "docs" / "data_quality.md"

def query(conn: sqlite3.Connection, name: str, sql: str, severity: str, implication: str) -> dict:
    return {"check_name": name, "affected_rows": int(pd.read_sql_query(sql, conn).iloc[0, 0]),
            "severity": severity, "action": "Preserved; investigate source timestamps/records; no silent deletion.",
            "business_implication": implication}

def main() -> None:
    checks = []
    with sqlite3.connect(DB) as c:
        specs = [
          ("orders_duplicate_order_id", "SELECT COUNT(*) FROM (SELECT order_id FROM orders GROUP BY 1 HAVING COUNT(*)>1)", "critical", "Order grain would be invalid."),
          ("customers_duplicate_customer_id", "SELECT COUNT(*) FROM (SELECT customer_id FROM customers GROUP BY 1 HAVING COUNT(*)>1)", "critical", "Customer mapping would be ambiguous."),
          ("order_items_duplicate_key", "SELECT COUNT(*) FROM (SELECT order_id,order_item_id FROM order_items GROUP BY 1,2 HAVING COUNT(*)>1)", "critical", "Item GMV could be duplicated."),
          ("orphan_order_items", "SELECT COUNT(*) FROM order_items i LEFT JOIN orders o USING(order_id) WHERE o.order_id IS NULL", "critical", "Items cannot be attributed to orders."),
          ("orphan_payments", "SELECT COUNT(*) FROM payments p LEFT JOIN orders o USING(order_id) WHERE o.order_id IS NULL", "critical", "Payments cannot be reconciled."),
          ("orphan_reviews", "SELECT COUNT(*) FROM reviews r LEFT JOIN orders o USING(order_id) WHERE o.order_id IS NULL", "warning", "Review relationship is incomplete."),
          ("orphan_product_references", "SELECT COUNT(*) FROM order_items i LEFT JOIN products p USING(product_id) WHERE p.product_id IS NULL", "critical", "Category sales would be incomplete."),
          ("orphan_seller_references", "SELECT COUNT(*) FROM order_items i LEFT JOIN sellers s USING(seller_id) WHERE s.seller_id IS NULL", "warning", "Seller operations would be incomplete."),
          ("null_approved_dates", "SELECT COUNT(*) FROM orders WHERE order_approved_at IS NULL", "info", "Expected for non-completed order states."),
          ("null_delivery_dates", "SELECT COUNT(*) FROM orders WHERE order_delivered_customer_date IS NULL", "info", "Expected for non-delivered order states."),
          ("negative_or_zero_item_price", "SELECT COUNT(*) FROM order_items WHERE price <= 0", "critical", "Product-sales value is invalid."),
          ("negative_freight", "SELECT COUNT(*) FROM order_items WHERE freight_value < 0", "critical", "Freight burden is invalid."),
          ("negative_or_zero_payment", "SELECT COUNT(*) FROM payments WHERE payment_value <= 0", "warning", "Zero values may be edge-case payment records; retain them."),
          ("delivery_before_purchase", "SELECT COUNT(*) FROM orders WHERE order_delivered_customer_date < order_purchase_timestamp", "critical", "Delivery duration would be impossible."),
          ("approval_before_purchase", "SELECT COUNT(*) FROM orders WHERE order_approved_at < order_purchase_timestamp", "critical", "Approval duration would be impossible."),
          ("carrier_before_approval_negative_shipping", "SELECT COUNT(*) FROM orders WHERE order_delivered_carrier_date < order_approved_at", "warning", "Creates negative shipping_time_days; exclude only from duration aggregates and retain audit flag."),
          ("delivery_after_estimate", "SELECT COUNT(*) FROM orders WHERE order_delivered_customer_date > order_estimated_delivery_date", "info", "These are genuine late-delivery outcomes, not invalid records."),
          ("impossible_delivery_duration_over_365_days", "SELECT COUNT(*) FROM orders WHERE julianday(order_delivered_customer_date)-julianday(order_purchase_timestamp)>365", "warning", "May distort delivery averages."),
          ("impossible_shipping_duration_over_365_days", "SELECT COUNT(*) FROM orders WHERE julianday(order_delivered_carrier_date)-julianday(order_approved_at)>365", "warning", "May distort shipping averages."),
          ("item_financial_outliers_iqr", "WITH b AS (SELECT price FROM order_items), q AS (SELECT percentile_cont(0.25) WITHIN GROUP (ORDER BY price) q1 FROM b) SELECT 0", "info", "Computed in Python-compatible fallback below."),
          ("payment_order_reconciliation_over_0_01", "WITH i AS (SELECT order_id,SUM(price+freight_value) v FROM order_items GROUP BY 1), p AS (SELECT order_id,SUM(payment_value) v FROM payments GROUP BY 1) SELECT COUNT(*) FROM i JOIN p USING(order_id) WHERE ABS(i.v-p.v)>0.01", "warning", "Differences may reflect vouchers/rounding; do not interchange payment and GMV."),
          ("item_order_reconciliation", "SELECT COUNT(*) FROM master_orders m LEFT JOIN (SELECT order_id,SUM(price) v FROM order_items GROUP BY 1) i USING(order_id) WHERE i.v IS NOT NULL AND ABS(m.items_price_total-i.v)>0.01", "critical", "Master order item aggregates would not be reliable."),
          ("orders_with_multiple_reviews", "SELECT COUNT(*) FROM (SELECT order_id FROM reviews GROUP BY 1 HAVING COUNT(*)>1)", "info", "Master table intentionally uses latest answered review."),
        ]
        for s in specs:
            if s[0] != "item_financial_outliers_iqr": checks.append(query(c, *s))
        prices = pd.read_sql_query("SELECT price FROM order_items", c).price
        q1, q3 = prices.quantile([.25,.75]); outliers = ((prices < q1-3*(q3-q1)) | (prices > q3+3*(q3-q1))).sum()
        checks.append({"check_name":"extreme_item_price_outliers_3iqr","affected_rows":int(outliers),"severity":"info","action":"Retained; investigate separately in product analysis.","business_implication":"Skewed ticket values can influence means and forecasts."})
    report = pd.DataFrame(checks).sort_values(["severity","check_name"])
    OUT.parent.mkdir(parents=True, exist_ok=True); report.to_csv(OUT, index=False)
    flagged = report[report.affected_rows.gt(0)][["check_name","affected_rows","severity","business_implication"]]
    DOC.write_text("# Data quality validation\n\nValidation is read-only: no observations were removed or clipped. The full machine-readable audit is `outputs/tables/data_quality_report.csv`.\n\n## Results\n\n" + flagged.to_markdown(index=False) + "\n\n## Timestamp correction policy\n\n`carrier_before_approval_negative_shipping` is a timestamp sequencing anomaly. The project preserves all affected orders and leaves the original notebook unchanged. Downstream shipping-duration metrics exclude only negative durations and disclose this rule; revenue and order counts retain these orders. Delivery after estimated date is a business outcome (late delivery), not an error.\n\n## Reconciliation policy\n\nGMV is calculated from order items (price plus freight), while payment value remains a separate payment metric. Differences are retained and reported because vouchers, rounding, and multi-payment behavior can produce valid non-equality.\n")
    print(report.to_string(index=False)); print(f"Wrote {OUT} and {DOC}")
if __name__ == "__main__": main()
