# Generated workbook — `olist_revenue_intelligence.twb`

Built by `python src/build_tableau_workbook.py`. **Open it and check it before relying on
it** — see "Status" below.

## What it contains

One data source (`olist_orders_flat.csv`, 99,441 rows, one row per order), seven
calculated fields, seven worksheets, and one dashboard.

| Worksheet | Shows |
|---|---|
| KPI GMV / KPI Orders / KPI AOV | Headline numbers as text marks |
| Monthly GMV | Delivered GMV by month |
| GMV by State | Delivered GMV by customer state |
| GMV by RFM Segment | Delivered GMV by segment |
| Review by Delivery Time | Mean review score by delivery-time bucket |

Calculated fields: `GMV`, `Delivered Orders`, `AOV`, `Avg Review Score`,
`Late Delivery Rate`, `Customers`, `Repeat Rate`.

## Why one flat file instead of the star schema

The extract is at **order grain** on purpose. Flattening orders and order items into one
table would repeat `order_total_value` once per line and inflate GMV — the exact failure
the main guide warns about. Customer segment attributes are constant per customer, so
they attach safely; per-customer monetary totals are deliberately excluded because they
*would* duplicate across a customer's orders.

The cost of this choice: **product category is not available in this workbook**, because
an order can span several categories. For category analysis, build the star schema from
`powerbi/` following `TABLEAU_GUIDE.md`. The two approaches are complementary — this
workbook is a fast start, the star schema is the better model.

## Status: structurally validated, not opened in Tableau

Tableau Desktop was not available on the machine that generated this file, so it has
**never been opened in Tableau**. What was verified:

| Check | Result |
|---|---|
| XML well-formed | pass |
| Parses under Tableau's own Document API (`tableaudocumentapi`) | pass — 1 datasource, 22 fields |
| `metadata-records` match the CSV header exactly | pass |
| Calculated-field formulas reference only fields that exist | pass |
| Shelf references point at declared fields | pass |
| CSV path resolves | pass |
| **Extract reproduces every known project KPI** | **pass** — see below |

Data verification, computed from the extract itself:

| Field | Extract | Expected |
|---|---:|---:|
| GMV | R$15,419,773.75 | R$15,419,773.75 |
| Delivered Orders | 96,478 | 96,478 |
| AOV | R$159.83 | R$159.83 |
| Avg Review Score | 4.156 | 4.156 |
| Late Delivery Rate | 8.11% | 8.11% |
| Customers | 93,358 | 93,358 |
| Repeat Rate | 3.0% | 3.0% |
| Champions GMV | R$4,449,285.48 | R$4,449,285.48 |
| SP GMV | R$5,769,703.15 | R$5,769,703.15 |

So the **data is right**. What is unverified is whether Tableau accepts the workbook
*chrome* — the worksheet and dashboard XML. Tableau is strict about that markup and
version-specific about parts of it.

## If it does not open

The data source is the valuable part and it is known good. Connect to
`tableau/olist_orders_flat.csv` as a new text-file connection, then add the seven
calculated fields from the table above (formulas are in `src/build_tableau_workbook.py`,
`CALCS`). That reproduces the workbook in a few minutes with no XML involved.

## Known limits

- The connection stores an **absolute path**. Move the project and Tableau will prompt you
  to locate the CSV — normal and recoverable.
- Written against workbook version 18.1 so Tableau upgrades it on open. Save immediately
  after opening to convert it to your version's format.
- No formatting, colours, sorting, or Top-N filters are applied. It is a working skeleton,
  not a finished report. `TABLEAU_GUIDE.md` covers the polish.
