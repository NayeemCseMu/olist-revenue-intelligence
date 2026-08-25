"""Generate a flat Tableau extract and a .twb workbook from the Olist warehouse.

Grain is ONE ROW PER ORDER. That is deliberate: flattening to line-item grain would
duplicate order_total_value once per line and inflate GMV -- the same trap the Tableau
guide warns about. Customer segment attributes are constant per customer, so they attach
safely; per-customer monetary totals are omitted because they would duplicate.

Product category is unavailable at this grain (an order may span categories). Build the
category view from the star schema per tableau/TABLEAU_GUIDE.md.
"""
from __future__ import annotations

import sqlite3
import uuid
from pathlib import Path
from xml.etree import ElementTree as ET

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "tableau"
CSV_NAME = "olist_orders_flat.csv"
VERSION = "18.1"

DS = "federated.0olist"
CONN = "textscan.0olist"

BUCKETS = [(0, 4, "0-3"), (4, 8, "4-7"), (8, 11, "8-10"), (11, 15, "11-14"),
           (15, 22, "15-21"), (22, 31, "22-30"), (31, 46, "31-45")]


def build_extract() -> pd.DataFrame:
    with sqlite3.connect(ROOT / "data" / "olist.db") as c:
        df = pd.read_sql_query("""
            SELECT m.order_id, m.customer_unique_id, m.customer_state, m.customer_city,
                   date(m.order_purchase_timestamp)            AS purchase_date,
                   m.order_status, m.order_total_value, m.items_price_total,
                   m.freight_value_total, m.review_score, m.is_late,
                   CAST(julianday(m.order_delivered_customer_date)
                        - julianday(m.order_purchase_timestamp) AS INT) AS delivery_days
            FROM master_orders m
        """, c)

    seg = pd.read_csv(ROOT / "powerbi" / "fact_customer_segments.csv",
                      usecols=["customer_unique_id", "rfm_segment", "frequency"])
    df = df.merge(seg, on="customer_unique_id", how="left")

    def bucket(d):
        if pd.isna(d) or d < 0:
            return None
        for lo, hi, label in BUCKETS:
            if lo <= d < hi:
                return label
        return "46+"

    df["delivery_bucket"] = df.delivery_days.map(bucket)
    df.to_csv(OUT / CSV_NAME, index=False)
    return df


# --- .twb construction ------------------------------------------------------------
# remote-type / local-type pairs Tableau writes for text connections.
TYPES = {"string": ("130", "string", "Count"), "real": ("5", "real", "Sum"),
         "integer": ("20", "integer", "Sum"), "date": ("133", "date", "Year")}

CALCS = [
    ("Calculation_1000001", "GMV", "real", "measure", "quantitative",
     'SUM(IF [order_status] = "delivered" THEN [order_total_value] END)'),
    ("Calculation_1000002", "Delivered Orders", "integer", "measure", "quantitative",
     'COUNTD(IF [order_status] = "delivered" THEN [order_id] END)'),
    ("Calculation_1000003", "AOV", "real", "measure", "quantitative",
     '[Calculation_1000001] / [Calculation_1000002]'),
    ("Calculation_1000004", "Avg Review Score", "real", "measure", "quantitative",
     'AVG(IF [order_status] = "delivered" THEN [review_score] END)'),
    ("Calculation_1000005", "Late Delivery Rate", "real", "measure", "quantitative",
     'SUM(IF [order_status] = "delivered" AND [is_late] = 1 THEN 1 END) '
     '/ SUM(IF [order_status] = "delivered" AND NOT ISNULL([is_late]) THEN 1 END)'),
    ("Calculation_1000006", "Customers", "integer", "measure", "quantitative",
     'COUNTD(IF [order_status] = "delivered" THEN [customer_unique_id] END)'),
    ("Calculation_1000007", "Repeat Rate", "real", "measure", "quantitative",
     'COUNTD(IF [order_status] = "delivered" AND [frequency] >= 2 THEN [customer_unique_id] END) '
     '/ [Calculation_1000006]'),
]


def sub(parent, tag, **attrs):
    return ET.SubElement(parent, tag, {k.replace("_", "-"): str(v) for k, v in attrs.items()})


def datasource_el(df: pd.DataFrame) -> ET.Element:
    ds = ET.Element("datasource", {"caption": "Olist orders", "inline": "true",
                                   "name": DS, "version": VERSION})
    conn = sub(ds, "connection", **{"class": "federated"})
    named = sub(conn, "named-connections")
    nc = sub(named, "named-connection", caption="olist_orders_flat", name=CONN)
    ET.SubElement(nc, "connection", {
        "class": "textscan", "directory": str(OUT), "filename": CSV_NAME,
        "password": "", "server": "", "validate": "no"})
    sub(conn, "relation", connection=CONN, name=CSV_NAME,
        table=f"[{CSV_NAME.replace('.csv', '')}#csv]", type="table")

    cols = {"order_id": "string", "customer_unique_id": "string", "customer_state": "string",
            "customer_city": "string", "purchase_date": "date", "order_status": "string",
            "order_total_value": "real", "items_price_total": "real",
            "freight_value_total": "real", "review_score": "real", "is_late": "real",
            "delivery_days": "integer", "rfm_segment": "string", "frequency": "integer",
            "delivery_bucket": "string"}

    recs = sub(conn, "metadata-records")
    for i, name in enumerate(df.columns):
        remote_type, local_type, agg = TYPES[cols[name]]
        r = sub(recs, "metadata-record", **{"class": "column"})
        ET.SubElement(r, "remote-name").text = name
        ET.SubElement(r, "remote-type").text = remote_type
        ET.SubElement(r, "local-name").text = f"[{name}]"
        ET.SubElement(r, "parent-name").text = f"[{CSV_NAME}]"
        ET.SubElement(r, "remote-alias").text = name
        ET.SubElement(r, "ordinal").text = str(i)
        ET.SubElement(r, "local-type").text = local_type
        ET.SubElement(r, "aggregation").text = agg
        ET.SubElement(r, "contains-null").text = "true"

    # Dimensions Tableau would otherwise guess as measures.
    for name in ("delivery_days", "frequency"):
        sub(ds, "column", datatype="integer", name=f"[{name}]", role="dimension", type="ordinal")
    sub(ds, "column", datatype="date", name="[purchase_date]", role="dimension", type="ordinal")

    for cname, caption, dtype, role, ctype, formula in CALCS:
        col = sub(ds, "column", caption=caption, datatype=dtype, name=f"[{cname}]",
                  role=role, type=ctype)
        ET.SubElement(col, "calculation", {"class": "tableau", "formula": formula})
    return ds


def worksheet_el(name: str, rows: str, cols: str, mark: str,
                 encodings: dict[str, str], deps: list[str]) -> ET.Element:
    ws = ET.Element("worksheet", {"name": name})
    table = sub(ws, "table")
    view = sub(table, "view")
    dss = sub(view, "datasources")
    sub(dss, "datasource", caption="Olist orders", name=DS)
    dep = sub(view, "datasource-dependencies", datasource=DS)
    for cname, caption, dtype, role, ctype, formula in CALCS:
        if cname in deps:
            col = sub(dep, "column", caption=caption, datatype=dtype, name=f"[{cname}]",
                      role=role, type=ctype)
            ET.SubElement(col, "calculation", {"class": "tableau", "formula": formula})
    for plain, dtype, role, ctype in (
            ("purchase_date", "date", "dimension", "ordinal"),
            ("customer_state", "string", "dimension", "nominal"),
            ("rfm_segment", "string", "dimension", "nominal"),
            ("delivery_bucket", "string", "dimension", "nominal")):
        if plain in deps:
            sub(dep, "column", datatype=dtype, name=f"[{plain}]", role=role, type=ctype)
    sub(view, "aggregation", value="true")

    sub(table, "style")
    panes = sub(table, "panes")
    pane = sub(panes, "pane")
    pview = sub(pane, "view")
    sub(pview, "breakdown", value="auto")
    sub(pane, "mark", **{"class": mark})
    enc = sub(pane, "encodings")
    for kind, ref in encodings.items():
        sub(enc, kind, column=ref)

    ET.SubElement(table, "rows").text = rows
    ET.SubElement(table, "cols").text = cols
    return ws


def build_twb(df: pd.DataFrame) -> Path:
    wb = ET.Element("workbook", {
        "source-platform": "mac", "version": VERSION,
        "xmlns:user": "http://www.tableausoftware.com/xml/user"})
    prefs = sub(wb, "preferences")
    sub(prefs, "preference", name="ui.encoding.shelf.height", value="24")
    sub(prefs, "preference", name="ui.shelf.height", value="26")

    dss = sub(wb, "datasources")
    dss.append(datasource_el(df))

    gmv = f"[{DS}].[sum:Calculation_1000001:qk]"
    sheets = [
        worksheet_el("KPI GMV", "", "", "Automatic",
                     {"text": gmv}, ["Calculation_1000001"]),
        worksheet_el("KPI Orders", "", "", "Automatic",
                     {"text": f"[{DS}].[usr:Calculation_1000002:qk]"}, ["Calculation_1000002"]),
        worksheet_el("KPI AOV", "", "", "Automatic",
                     {"text": f"[{DS}].[usr:Calculation_1000003:qk]"}, ["Calculation_1000003"]),
        worksheet_el("Monthly GMV", gmv, f"[{DS}].[tmn:purchase_date:qk]", "Line",
                     {}, ["Calculation_1000001", "purchase_date"]),
        worksheet_el("GMV by State", f"[{DS}].[none:customer_state:nk]", gmv, "Bar",
                     {}, ["Calculation_1000001", "customer_state"]),
        worksheet_el("GMV by RFM Segment", f"[{DS}].[none:rfm_segment:nk]", gmv, "Bar",
                     {}, ["Calculation_1000001", "rfm_segment"]),
        worksheet_el("Review by Delivery Time",
                     f"[{DS}].[usr:Calculation_1000004:qk]",
                     f"[{DS}].[none:delivery_bucket:nk]", "Bar",
                     {}, ["Calculation_1000004", "delivery_bucket"]),
    ]
    wss = sub(wb, "worksheets")
    for s in sheets:
        wss.append(s)

    dbs = sub(wb, "dashboards")
    db = sub(dbs, "dashboard", name="Executive Overview")
    sub(db, "style")
    zones = sub(db, "zones")
    outer = sub(zones, "zone", h="100000", id="1", type_v2="layout-basic", w="100000", x="0", y="0")
    kpi_row = sub(outer, "zone", h="18000", id="2", param="vert", type_v2="layout-flow",
                  w="100000", x="0", y="0")
    for i, nm in enumerate(("KPI GMV", "KPI Orders", "KPI AOV")):
        sub(kpi_row, "zone", h="18000", id=str(10 + i), name=nm,
            w=str(100000 // 3), x=str(i * (100000 // 3)), y="0")
    sub(outer, "zone", h="42000", id="20", name="Monthly GMV", w="100000", x="0", y="18000")
    sub(outer, "zone", h="40000", id="21", name="GMV by State", w="50000", x="0", y="60000")
    sub(outer, "zone", h="40000", id="22", name="GMV by RFM Segment", w="50000",
        x="50000", y="60000")

    windows = sub(wb, "windows", **{"source-height": "30"})
    for s in sheets:
        w = sub(windows, "window", **{"class": "worksheet", "name": s.get("name")})
        sub(w, "cards")
    sub(windows, "window", **{"class": "dashboard", "name": "Executive Overview"})

    path = OUT / "olist_revenue_intelligence.twb"
    ET.indent(wb, space="  ")
    xml = ET.tostring(wb, encoding="unicode")
    path.write_text("<?xml version='1.0' encoding='utf-8' ?>\n\n" + xml + "\n")
    return path


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    data = build_extract()
    print(f"extract: {OUT / CSV_NAME}  rows={len(data):,} cols={len(data.columns)}")
    p = build_twb(data)
    print(f"workbook: {p}  ({p.stat().st_size:,} bytes)")
