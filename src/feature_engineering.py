"""Build leakage-safe daily and weekly Olist delivered-product-sales datasets."""
from __future__ import annotations

from pathlib import Path
import sqlite3
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
TARGET = "delivered_product_sales_value"
# Delivered-status labels are right-censored at the source extract boundary. The final
# 29 purchase dates (Aug 1--29) sharply collapse because later purchases had insufficient
# time to be delivered, so this fixed maturity cutoff protects the modeling target.
FORECAST_CUTOFF = pd.Timestamp("2018-07-31")


def add_features(data: pd.DataFrame) -> pd.DataFrame:
    """Create calendar and history-only features; target at t is never an input at t."""
    result = data.copy()
    result["day_of_week"] = result.index.dayofweek
    result["week_of_year"] = result.index.isocalendar().week.astype(int)
    result["month"] = result.index.month
    result["quarter"] = result.index.quarter
    result["year"] = result.index.year
    result["trend"] = range(len(result))
    for lag in (1, 7, 14, 28):
        result[f"lag_{lag}"] = result[TARGET].shift(lag)
    for window in (7, 14, 28):
        result[f"rolling_mean_{window}"] = result[TARGET].shift(1).rolling(window).mean()
    result["rolling_std_28"] = result[TARGET].shift(1).rolling(28).std()
    return result


def build() -> tuple[pd.DataFrame, pd.DataFrame]:
    """Return full-history daily features and weekly target; persist both for auditability."""
    with sqlite3.connect(ROOT / "data" / "olist.db") as connection:
        query = """
            SELECT date(o.order_purchase_timestamp) AS date,
                   SUM(i.price) AS delivered_product_sales_value
            FROM order_items AS i
            JOIN orders AS o USING (order_id)
            WHERE o.order_status = 'delivered'
            GROUP BY 1 ORDER BY 1
        """
        observed = pd.read_sql_query(query, connection, parse_dates=["date"]).set_index("date")

    # An absent calendar date means no delivered order purchased that day, therefore zero target.
    daily_target = observed.asfreq("D", fill_value=0.0).loc[:FORECAST_CUTOFF]
    daily_target.index.name = "date"
    daily = add_features(daily_target)
    weekly = daily_target.resample("W-MON", label="left", closed="left").sum()
    weekly.index.name = "week_start"

    output = ROOT / "outputs" / "tables"
    output.mkdir(parents=True, exist_ok=True)
    daily.reset_index().to_csv(output / "forecast_daily_features.csv", index=False)
    weekly.reset_index().to_csv(output / "forecast_weekly_target.csv", index=False)
    pd.DataFrame({"first_date": [daily.index.min()], "last_date": [daily.index.max()],
                  "maturity_cutoff": [FORECAST_CUTOFF], "excluded_right_censored_days": [int((observed.index > FORECAST_CUTOFF).sum())],
                  "calendar_days": [len(daily)], "zero_sales_dates": [int((daily[TARGET] == 0).sum())]}).to_csv(
        output / "forecast_dataset_audit.csv", index=False
    )
    return daily, weekly


if __name__ == "__main__":
    daily_data, weekly_data = build()
    print(f"daily={daily_data.shape}; weekly={weekly_data.shape}")
