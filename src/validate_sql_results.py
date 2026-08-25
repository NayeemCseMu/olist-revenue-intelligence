"""Reconcile SQL export totals to independent Python sqlite aggregations."""
from __future__ import annotations
import csv
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def main() -> None:
    result_dir = ROOT / "outputs" / "sql_results"
    with (result_dir / "02_revenue_kpis.csv").open(newline="") as handle:
        monthly = list(csv.DictReader(handle))
    sql_orders = sum(int(row["orders"]) for row in monthly)
    sql_gmv = sum(float(row["gmv"]) for row in monthly)
    sql_customers = sum(1 for _ in csv.DictReader((result_dir / "03_customer_analytics.csv").open(newline="")))
    with sqlite3.connect(ROOT / "data" / "olist.db") as connection:
        py_orders, py_gmv = connection.execute(
            "SELECT COUNT(*), SUM(order_total_value) FROM master_orders WHERE order_status='delivered'"
        ).fetchone()
        py_customers = connection.execute(
            "SELECT COUNT(DISTINCT customer_unique_id) FROM master_orders WHERE order_status='delivered'"
        ).fetchone()[0]
    rows = [
        ("monthly_delivered_order_count", sql_orders, py_orders),
        ("monthly_delivered_gmv", sql_gmv, py_gmv),
        ("distinct_delivered_customers", sql_customers, py_customers),
    ]
    output = result_dir / "sql_python_reconciliation.csv"
    with output.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=["check", "sql_value", "python_value", "difference", "status"])
        writer.writeheader()
        for check, sql_value, python_value in rows:
            difference = float(sql_value) - float(python_value)
            status = "pass" if abs(difference) <= 0.01 else "discrepancy"
            writer.writerow({"check": check, "sql_value": sql_value, "python_value": python_value,
                             "difference": difference, "status": status})
            assert status == "pass", f"{check}: SQL/Python discrepancy {difference}"
    print(f"Reconciled {len(rows)} checks: {output}")

if __name__ == "__main__":
    main()
