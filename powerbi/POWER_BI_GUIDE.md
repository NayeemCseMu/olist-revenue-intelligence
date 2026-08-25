# Building the Olist Report in Power BI — A Beginner's Walkthrough

This guide takes you from a folder of CSV files to a finished five-page Power BI report. It assumes you have never opened Power BI before. Every click, every formula, and every number you should expect to see is written out.

Work through it in order. Sections 1–5 build the foundation; if you skip them and jump to the charts, nothing will work.

---

## 0. Before you start: you are on a Mac

**Power BI Desktop does not run on macOS.** Microsoft only ships it for Windows. There is no Mac version, and there never has been. This is the first thing you need to solve, and no amount of following the rest of this guide will work around it.

Your realistic options:

| Option | Cost | Notes |
|---|---|---|
| **Windows VM (recommended)** | Parallels ~$100/yr, UTM free | Install Windows 11 on your Mac, then Power BI Desktop inside it. On Apple Silicon, Windows 11 ARM runs the x64 Power BI build through emulation — slower, but it works. Give the VM at least 8 GB RAM. |
| **Power BI Service (browser)** | Free tier | `app.powerbi.com` runs in Safari/Chrome. **But** the free tier requires a work or school email — a `gmail.com` address cannot sign up. If you have a university address, use it. Modeling in the browser is also more limited than Desktop. |
| **Cloud Windows PC** | Windows 365 / Azure VM, hourly | Rent a Windows desktop in the browser. Good if you only need it for a few days. |

The rest of this guide assumes **Power BI Desktop on Windows**. Download it free from the Microsoft Store inside Windows (search "Power BI Desktop"), which keeps it auto-updated.

> If you cannot get Windows at all, say so — the same star schema and the same measures can be rebuilt in Tableau Public (free, native Mac) or in Metabase, and I can rewrite this guide for whichever you choose.

---

## 1. The ten-minute mental model

Before clicking anything, understand these four ideas. Beginners who skip this spend days fighting symptoms of not knowing them.

### 1.1 Facts and dimensions

Your data splits into two kinds of table:

- A **fact table** holds *events you measure*. One row = one thing that happened. `fact_orders` (one row per order), `fact_order_items` (one row per product line). These contain numbers you add up: values, counts.
- A **dimension table** holds *things you slice by*. One row = one entity. `dim_customer` (one row per customer), `dim_product` (one row per product), `dim_date` (one row per day). These contain labels you filter and group by: city, category, month.

The mental test: *"Would I ever put this on the axis of a chart?"* → dimension. *"Would I ever sum this?"* → fact.

### 1.2 The star schema

Arrange facts in the middle, dimensions around the edge, joined by keys. Drawn out, it looks like a star — hence the name.

```mermaid
graph TD
    DD[dim_date]
    DC[dim_customer]
    DP[dim_product]
    DS[dim_seller]
    FCS[fact_customer_segments]
    FO[fact_orders]
    FOI[fact_order_items]
    FF[fact_forecasts]

    FCS -->|customer_unique_id| DC
    DC -->|customer_id| FO
    DD -->|Date| FO
    DD -->|Date| FF
    FO -->|order_id| FOI
    DP -->|product_id| FOI
    DS -->|seller_id| FOI
```

Arrows show the direction filters travel. Click a category in `dim_product` and the filter flows *down the arrow* into `fact_order_items`, shrinking what gets summed. Filters flow from the "one" side to the "many" side, never backwards by default.

Two tables sit outside the star on purpose — `fact_revenue_opportunities` and `fact_scenarios`. They are pre-aggregated summaries at their own grain, and connecting them would create ambiguity. They get their own page with their own slicers. A table with no relationships is called a **disconnected table**, and it is a legitimate design choice, not a mistake.

### 1.3 Columns versus measures

This is the single most common beginner confusion.

- A **column** is computed once per row, when the data loads, and is stored. Use for labels and categories. `Month Name` is a column.
- A **measure** is computed on the fly, every time a visual refreshes, *for whatever slice the user is looking at*. Use for anything you aggregate. `AOV` must be a measure.

Why it matters: if you make AOV a column (`order_total_value / 1`), then drag it to a card, Power BI sums 96,478 individual AOVs and shows you a meaningless millions-sized number. As a measure, `DIVIDE([GMV], [Orders])`, it correctly recomputes for the whole selection, for one month, for one state — whatever is on screen.

**Rule of thumb: if it involves division, or "average", or "rate", or "%", it is a measure. Always.**

### 1.4 DAX

DAX is the formula language. It looks like Excel but behaves differently — it operates on whole columns and tables, not cells. You only need about eight functions for this report, and they are all in Section 5.

---

## 2. Step one: load the data

1. Open Power BI Desktop. Close the splash screen.
2. **Home** ribbon → **Get data** → **Text/CSV**.
3. Navigate to your `powerbi` folder. Select `fact_orders.csv`. Click **Open**.
4. A preview window appears. **Do not click Load.** Click **Transform Data** instead. This opens Power Query, where you fix data types before anything gets imported. Loading first and fixing later is how people end up with broken date axes.

You are now in the Power Query Editor. Repeat the Get Data step for all nine files:

`fact_orders`, `fact_order_items`, `fact_customer_segments`, `fact_forecasts`, `fact_revenue_opportunities`, `fact_scenarios`, `dim_customer`, `dim_product`, `dim_seller`

> **Faster alternative:** **Get data → More → Folder**, point at the `powerbi` directory, and it pulls all CSVs at once. This is convenient but combines them awkwardly for beginners. Load them one at a time the first time you do this.

### 2.1 Set the locale — do this now, not later

Your CSV dates are written `2017-10-02 10:56:33` (year-month-day). If Windows is set to a region that expects day/month/year, Power BI will silently misread some dates and fail on others.

**File → Options and settings → Options → Current File → Regional Settings → Locale for import → English (United States)**.

Then reload. This one setting prevents the most common and most confusing class of import bug.

---

## 3. Step two: fix the data types in Power Query

In the Power Query Editor, select each table on the left and check the small icon at the top of each column. That icon is the data type. Fix any that are wrong by clicking the icon and choosing the correct type.

### 3.1 fact_orders

| Column | Correct type |
|---|---|
| `order_id`, `customer_id` | Text |
| `order_purchase_timestamp` | Date/Time |
| `order_status` | Text |
| `order_total_value`, `items_price_total`, `freight_value_total` | Decimal Number |
| `review_score` | Decimal Number |
| `is_late` | Decimal Number |

**Now add a date-only column.** `dim_date` will have one row per day, but `order_purchase_timestamp` includes a time. A relationship between them would match almost nothing, because `2017-10-02 10:56:33` is not equal to `2017-10-02 00:00:00`.

1. Select the `order_purchase_timestamp` column.
2. **Add Column** ribbon → **Date** → **Date Only**.
3. A new column appears. Double-click its header and rename it to `purchase_date`.

This is the column you will build the date relationship on. The original timestamp stays for reference.

> Some columns contain blanks and that is correct, not a data error: `review_score` is blank for 768 orders that were never reviewed, and `is_late` is blank for 2,965 orders that were never delivered. Do not fill these with zeros. A blank means "not applicable"; a zero would mean "on time", and would understate your late-delivery rate.

### 3.2 fact_forecasts

| Column | Correct type |
|---|---|
| `date` | **Date** (not Date/Time) |
| `actual`, `forecast`, `lower_bound`, `upper_bound` | Decimal Number |
| `model`, `period_type` | Text |

The `actual` column is deliberately blank for the 28 `Future` rows — that is what makes the actual line stop where the forecast begins on your chart. Leave it blank.

### 3.3 The remaining tables

- `fact_order_items` — `price` and `freight_value` as Decimal Number; all ids as Text.
- `fact_customer_segments` — `recency_days`, `frequency`, `r_score`, `f_score`, `m_score`, `rfm_score`, `kmeans_cluster` as Whole Number; `monetary_gmv` as Decimal Number; `first_purchase` and `last_purchase` as Date/Time; `rfm_segment` and `customer_unique_id` as Text.
- `fact_revenue_opportunities` — `orders` as Whole Number; `gmv`, `aov`, `review_score`, `late_rate`, `freight_burden`, `opportunity_score` as Decimal Number; `category`, `customer_state`, `opportunity_type` as Text.
- `fact_scenarios` — `projected_gmv` and `incremental_gmv` as Decimal Number; the rest Text.
- `dim_customer`, `dim_product`, `dim_seller` — everything Text.

When all nine look right, click **Close & Apply** (top-left of Power Query). Power BI loads the data. `fact_order_items` has 112,650 rows and takes a moment.

---

## 4. Step three: create the date table

Every Power BI model needs a dedicated date table. Power BI's automatic date handling is limited and creates hidden tables that will confuse you later. Turn it off and build your own.

**File → Options and settings → Options → Current File → Data Load → uncheck "Auto date/time".**

Now create the table. Go to the **Modeling** ribbon → **New table**, and paste this:

```dax
dim_date =
ADDCOLUMNS (
    CALENDAR ( DATE ( 2016, 9, 1 ), DATE ( 2018, 12, 31 ) ),
    "Year", YEAR ( [Date] ),
    "Month Number", MONTH ( [Date] ),
    "Month Name", FORMAT ( [Date], "MMM" ),
    "Year-Month", FORMAT ( [Date], "YYYY-MM" ),
    "Quarter", "Q" & QUARTER ( [Date] ),
    "Day of Week", FORMAT ( [Date], "ddd" ),
    "Day of Week Number", WEEKDAY ( [Date], 2 )
)
```

Press Enter. A new table appears with 852 rows.

**Why that date range?** Your orders run from 2016-09-04 to 2018-10-17, and your forecasts extend to 2018-08-28. The date table must cover every date in every table it connects to, and must contain complete years. Starting 2016-09-01 and ending 2018-12-31 does both.

> **Alternative:** `powerbi/dim_date.csv` contains exactly this table as a file, generated by `src/optimization.py` for the Tableau build. You can import it instead of writing the DAX. The DAX version is better practice in Power BI — it needs no external file and cannot go stale — so prefer it here unless you want the two tools reading identical data.

**Mark it as a date table.** Select `dim_date` in the Data pane → **Table tools** ribbon → **Mark as date table** → choose the `Date` column → OK. This unlocks the time-intelligence functions you will use for month-over-month growth.

**Fix the month sort order.** Right now "Apr" would sort before "Feb" because Power BI sorts text alphabetically. Select the `Month Name` column → **Column tools** ribbon → **Sort by column** → choose `Month Number`.

---

## 5. Step four: build the relationships

Switch to **Model view** — the third icon down the left edge, looking like a small diagram. You will see your ten tables as boxes. Drag them into a rough star: facts in the centre, dimensions around them.

Power BI will have auto-detected some relationships. **Delete all of them** and build them deliberately — auto-detection guesses, and one of its guesses here will be wrong. Click each connecting line and press Delete.

### 5.1 Create each relationship

To create one: drag the key column from one table onto the matching column in the other. Then double-click the resulting line to check its settings.

| # | From (one side) | To (many side) | Cardinality | Cross-filter |
|---|---|---|---|---|
| 1 | `dim_date[Date]` | `fact_orders[purchase_date]` | One to many | Single |
| 2 | `dim_date[Date]` | `fact_forecasts[date]` | One to many | Single |
| 3 | `dim_customer[customer_id]` | `fact_orders[customer_id]` | One to one | Both (forced) |
| 4 | `fact_orders[order_id]` | `fact_order_items[order_id]` | One to many | Single |
| 5 | `dim_product[product_id]` | `fact_order_items[product_id]` | One to many | Single |
| 6 | `dim_seller[seller_id]` | `fact_order_items[seller_id]` | One to many | Single |
| 7 | `fact_customer_segments[customer_unique_id]` | `dim_customer[customer_unique_id]` | One to many | Single |

Make sure every relationship is **Active** (the checkbox in the dialog). Active relationships are solid lines; inactive ones are dashed.

### 5.2 Two of these need explanation

**Relationship 3 is one-to-one, and that is correct here.** In this dataset Olist issues a fresh `customer_id` for every single order — 99,441 orders, 99,441 customer ids. So `dim_customer` and `fact_orders` line up exactly one for one. Power BI will detect this and force the cross-filter direction to **Both**; you cannot change it, and you do not need to.

**Relationship 7 points backwards from what you would expect, and this is the important one.** Your instinct will be to drag from `dim_customer` to `fact_customer_segments`, because "dimensions filter facts". Power BI will refuse, or will create something broken.

Here is why. `dim_customer` has 99,441 rows but only **96,096 distinct** `customer_unique_id` values — the same real person appears multiple times, once per order they placed. `fact_customer_segments` has 93,358 rows and every `customer_unique_id` in it is unique, because it is one row per real customer.

The "one" side of a relationship must have unique keys. Here that is the segments table, not the customer table. So the relationship runs **from** `fact_customer_segments` **to** `dim_customer`.

The practical consequence is good: a filter on RFM segment flows into `dim_customer`, and from there (via relationship 3) into `fact_orders`. So slicing by "Champions" correctly filters your GMV. Test this as soon as you have measures — it is the model's most fragile link.

> **Note on naming:** `fact_customer_segments` behaves as a dimension in this model despite its name. The name reflects how it was exported, not its role. Renaming it `dim_customer_segment` would be more honest if you want to tidy the model.

### 5.3 The two disconnected tables

Leave `fact_revenue_opportunities` and `fact_scenarios` with no relationships at all. Park them at the edge of the diagram.

`fact_revenue_opportunities` is at category-and-state grain — 1,388 pre-aggregated rows. Its `category` column is not unique and neither is `customer_state`, so any relationship you build would be ambiguous and would produce wrong totals. Use its own columns directly as slicers on its own page.

---

## 6. Step five: write the measures

Create a home for them first. **Home → Enter data**, name the table `_Measures`, click Load. It creates a one-column dummy table. After you add your first measure to it, right-click that dummy `Column1` and hide it. The underscore keeps `_Measures` at the top of the Data pane.

For each measure below: select `_Measures` → **Home → New measure** → paste → Enter.

### 6.1 Core revenue

Every revenue figure in this project is defined as *delivered orders only*. That rule is not optional — it comes from `docs/metric_definitions.md` — so it is baked into each measure rather than left to whoever builds the visual.

```dax
Delivered Orders = CALCULATE ( DISTINCTCOUNT ( fact_orders[order_id] ), fact_orders[order_status] = "delivered" )
```

```dax
GMV = CALCULATE ( SUM ( fact_orders[order_total_value] ), fact_orders[order_status] = "delivered" )
```

```dax
Product Sales = CALCULATE ( SUM ( fact_orders[items_price_total] ), fact_orders[order_status] = "delivered" )
```

```dax
Freight = CALCULATE ( SUM ( fact_orders[freight_value_total] ), fact_orders[order_status] = "delivered" )
```

```dax
AOV = DIVIDE ( [GMV], [Delivered Orders] )
```

`CALCULATE` is the function to understand. It evaluates the first argument *after* applying the filters you list. Read it as: "sum the order value, but first restrict to delivered orders."

`DIVIDE` is Power BI's safe division — it returns blank instead of an error when the denominator is zero. Never use the `/` operator for measures.

### 6.2 Item-level GMV for category and seller analysis

`fact_orders` has no product category — categories live at the item level. This measure sums at item grain while still respecting the delivered filter, which reaches it through relationship 4.

```dax
Item GMV =
CALCULATE (
    SUMX ( fact_order_items, fact_order_items[price] + fact_order_items[freight_value] ),
    fact_orders[order_status] = "delivered"
)
```

`SUMX` walks the table row by row, computes the expression for each row, and adds up the results. You need it here because you are summing *price plus freight*, a calculation that does not exist as a stored column.

**`Item GMV` and `GMV` must return exactly the same grand total: 15,419,773.75.** They arrive by different paths — one through order aggregates, one through item lines. If they disagree, a relationship is wrong. This is a genuinely useful check, so build both.

### 6.3 Operations

```dax
Late Delivery Rate =
VAR Delivered = CALCULATETABLE ( fact_orders, fact_orders[order_status] = "delivered" )
VAR WithFlag = FILTER ( Delivered, NOT ISBLANK ( fact_orders[is_late] ) )
RETURN
    DIVIDE ( COUNTROWS ( FILTER ( WithFlag, fact_orders[is_late] = 1 ) ), COUNTROWS ( WithFlag ) )
```

The two-step filter is deliberate. Orders that were never delivered have a blank `is_late` and must be excluded from *both* halves of the fraction — otherwise the denominator inflates and the rate is understated. `VAR` stores an intermediate result and makes the logic readable.

```dax
Avg Review Score = CALCULATE ( AVERAGE ( fact_orders[review_score] ), fact_orders[order_status] = "delivered" )
```

`AVERAGE` ignores blanks automatically, so the 768 unreviewed orders drop out correctly with no extra work.

### 6.4 Customers

```dax
Customers = DISTINCTCOUNT ( fact_customer_segments[customer_unique_id] )
```

```dax
Repeat Customers = CALCULATE ( DISTINCTCOUNT ( fact_customer_segments[customer_unique_id] ), fact_customer_segments[frequency] >= 2 )
```

```dax
Repeat Rate = DIVIDE ( [Repeat Customers], [Customers] )
```

```dax
Customer GMV = SUM ( fact_customer_segments[monetary_gmv] )
```

### 6.5 Growth

These need `dim_date` marked as a date table — if you skipped that in Section 4, go back.

```dax
GMV Previous Month = CALCULATE ( [GMV], DATEADD ( dim_date[Date], -1, MONTH ) )
```

```dax
GMV MoM % = DIVIDE ( [GMV] - [GMV Previous Month], [GMV Previous Month] )
```

```dax
GMV Previous Year = CALCULATE ( [GMV], DATEADD ( dim_date[Date], -1, YEAR ) )
```

### 6.6 Forecasting

```dax
Forecast = SUM ( fact_forecasts[forecast] )
```

```dax
Forecast Actual = SUM ( fact_forecasts[actual] )
```

```dax
Forecast Lower = SUM ( fact_forecasts[lower_bound] )
```

```dax
Forecast Upper = SUM ( fact_forecasts[upper_bound] )
```

```dax
Backtest WAPE % =
VAR Scored = FILTER ( fact_forecasts, NOT ISBLANK ( fact_forecasts[actual] ) )
RETURN
    DIVIDE (
        SUMX ( Scored, ABS ( fact_forecasts[actual] - fact_forecasts[forecast] ) ),
        SUMX ( Scored, ABS ( fact_forecasts[actual] ) )
    )
```

That last one recreates the accuracy metric from scratch inside Power BI. **It should return 27.72%**, matching `outputs/tables/forecast_test_metrics.csv`. Seeing your dashboard independently reproduce the Python result is the strongest evidence your model is wired correctly.

### 6.7 Opportunities

```dax
Opportunity GMV = SUM ( fact_revenue_opportunities[gmv] )
```

```dax
Avg Opportunity Score = AVERAGE ( fact_revenue_opportunities[opportunity_score] )
```

```dax
Avg Freight Burden = AVERAGE ( fact_revenue_opportunities[freight_burden] )
```

```dax
Avg Opportunity Late Rate = AVERAGE ( fact_revenue_opportunities[late_rate] )
```

Note that this is a *different* measure from `[Late Delivery Rate]` in Section 6.3. That one is computed from raw orders; this one averages the pre-aggregated per-cell rates in the opportunities table. They will not match exactly, because an average of rates is not the same as a rate of totals. Keep them separate and never put them on the same visual.

### 6.8 Format them

Formatting is not decoration — an unformatted `0.0811` is unreadable on a dashboard. Select each measure and use the **Measure tools** ribbon:

- `GMV`, `Product Sales`, `Freight`, `AOV`, `Customer GMV`, `Opportunity GMV`, all forecast measures → **Currency**, and set the symbol to `R$` (Brazilian real — these values are BRL, not dollars).
- `Late Delivery Rate`, `Repeat Rate`, `GMV MoM %`, `Backtest WAPE %` → **Percentage**, 1 decimal place.
- `Delivered Orders`, `Customers`, `Repeat Customers` → **Whole number**, comma separator on.
- `Avg Review Score` → 2 decimal places.

---

## 7. Step six: build the five pages

Switch to **Report view** (top icon on the left edge). Add pages with the `+` at the bottom.

General method for any visual: click a chart type in the **Visualizations** pane to place an empty one, then drag fields from the **Data** pane into the wells beneath (X-axis, Y-axis, Legend, Values). Resize by dragging corners.

### Page 1 — Executive Overview

A KPI header across the top, one big trend below, supporting detail at the bottom.

**KPI cards** — place five **Card** visuals in a row:

| Card | Field | Expected |
|---|---|---|
| GMV | `[GMV]` | R$15.42M |
| Delivered Orders | `[Delivered Orders]` | 96,478 |
| AOV | `[AOV]` | R$159.83 |
| Avg Review Score | `[Avg Review Score]` | 4.16 |
| Late Delivery Rate | `[Late Delivery Rate]` | 8.1% |

**Monthly GMV trend** — a **Line chart**. X-axis: `dim_date[Year-Month]`. Y-axis: `[GMV]`.

You will see revenue climb from near zero in late 2016, and you will see it collapse at the right-hand edge. That collapse is not a business event — it is the data extract ending mid-flow, with recent orders not yet marked delivered. Add a text box saying so. An unexplained cliff on the front page is the fastest way to lose a reader's trust.

**Repeat rate card** — a **Card** with `[Repeat Rate]`. It reads **3.0%**. That is genuinely low, and it is the single most interesting number on the page: this is a marketplace with almost no repeat purchasing.

**Slicer** — a **Slicer** visual with `dim_date[Year]`. Set its format to Dropdown in the Format pane.

### Page 2 — Revenue Intelligence

**GMV by category** — a **Bar chart** (horizontal). Y-axis: `dim_product[product_category_name_english]`. X-axis: `[Item GMV]`. In the Filters pane, set a **Top N** filter on the axis: Top 10 by `[Item GMV]`.

Expected top row: `health_beauty` at R$1,412,090, then `watches_gifts`, `bed_bath_table`, `sports_leisure`, `computers_accessories`.

**GMV by state** — a **Bar chart**. Y-axis: `dim_customer[customer_state]`, X-axis: `[GMV]`, Top 10.

Expected: SP at R$5,769,703 across 40,501 orders — roughly 37% of all revenue from one state.

> **If you want a map instead:** Brazilian two-letter codes like `SP` are ambiguous to Power BI's geocoder. Add a calculated column on `dim_customer` — `State Geo = dim_customer[customer_state] & ", Brazil"` — then select it, open **Column tools → Data category → State or Province**. Use that in a Map visual. The bar chart is more reliable and usually more readable; treat the map as optional polish.

**Product sales vs freight** — a **Stacked column chart**. X-axis: `dim_date[Year-Month]`. Y-axis: `[Product Sales]` and `[Freight]` together. Freight runs at roughly 14% of GMV (R$2.20M of R$15.42M) and is visible as a consistent band.

**Month-over-month growth** — a **Line chart**. X-axis: `dim_date[Year-Month]`, Y-axis: `[GMV MoM %]`.

### Page 3 — Customer Intelligence

**Segment summary** — a **Table** visual. Rows: `fact_customer_segments[rfm_segment]`. Values: `[Customers]` and `[Customer GMV]`.

Expected, and worth checking carefully:

| Segment | Customers | Historical GMV |
|---|---:|---:|
| Champions | 15,245 | R$4,449,285 |
| Loyal | 31,044 | R$5,987,720 |
| Potential loyalist | 31,949 | R$4,001,694 |
| At risk / low value | 15,120 | R$981,074 |

Champions are 16% of customers and 29% of revenue.

**Segment slicer** — a **Slicer** with `fact_customer_segments[rfm_segment]`.

**This is your model test.** Put a `[GMV]` card next to it and click "Champions". The card must change. If it does not move, relationship 7 is built backwards — go back to Section 5.2. Nothing else on this page will be trustworthy until that card responds.

**Recency vs monetary** — a **Scatter chart**. X-axis: `fact_customer_segments[recency_days]`, Y-axis: `fact_customer_segments[monetary_gmv]`, Legend: `fact_customer_segments[rfm_segment]`, Details: `fact_customer_segments[customer_unique_id]`. Cap it — set a Top N filter of 5,000 on Details, or the visual will crawl trying to plot 93,358 points.

### Page 4 — Forecasting

**Actual vs forecast** — a **Line chart**. X-axis: `fact_forecasts[date]`. Y-axis, in this order: `[Forecast Actual]`, `[Forecast]`, `[Forecast Lower]`, `[Forecast Upper]`.

Read what it shows: the actual line covers 4–31 July and then stops. Forecast runs across both the July backtest window (where you can see how close it got) and the August horizon (where there is nothing to compare against). The two bounds form the 90% interval.

Format the bounds as dashed, lighter lines: **Format pane → Lines → pick each series → Line style: Dashed**, and drop their transparency. The point forecast should dominate visually; the interval should recede.

**Accuracy card** — a **Card** with `[Backtest WAPE %]`. **27.7%.** Put it directly beside the chart, not tucked in a corner. A forecast shown without its error is a forecast that will be over-trusted.

**Period slicer** — a **Slicer** with `fact_forecasts[period_type]`, values `Backtest` and `Future`.

**Required label** — a text box: *"August values are forecast, not realized revenue. Model: SARIMA(1,1,1)x(1,0,1,7). Test WAPE 27.7% — suitable for aggregate planning, not daily commitments."*

That sentence is not optional decoration. Someone will screenshot this page, and the screenshot needs to carry its own caveat.

### Page 5 — Revenue Opportunities

This page uses only the disconnected tables. Slicers from other pages will not affect it — that is expected.

**Opportunity matrix** — a **Scatter chart**:

- X-axis: `[Avg Freight Burden]`
- Y-axis: `[Avg Opportunity Late Rate]`
- Size: `[Opportunity GMV]`
- Legend: `fact_revenue_opportunities[opportunity_type]`
- Details: `fact_revenue_opportunities[category]`

Read it bottom-left: low freight burden and low late rate, with a large bubble, is a category already earning well without operational drag. Top-right with a large bubble is the more actionable finding — real revenue being held back by delivery and freight problems you could fix.

**Top opportunities** — a **Table**. Columns: `category`, `customer_state`, `orders`, `gmv`, `opportunity_score`, `opportunity_type`. Sort descending by `opportunity_score`. Filter `orders` to 30 or more.

**That filter matters.** The scoring formula uses percentile ranks, so a category-state pair with a *single* order can post a high score on nothing. The first row of the raw file is `agro_industry_and_commerce` in AL — one order, review score 1.0, late — scoring 41.6. Without a volume floor this table recommends noise. Set the threshold explicitly and visibly.

**Scenarios** — a **Table** on `fact_scenarios`: `scenario`, `projected_gmv`, `incremental_gmv`, `assumption`.

Two warnings to carry onto the page. First, add a text box: *"Scenarios are arithmetic assumptions, not causal predictions. A 5% AOV increase is not achievable simply by deciding to have one."* Second, the "Freight burden reduction 10%" row shows **zero** incremental GMV — it is an unimplemented placeholder in `src/optimization.py`, not a finding that freight reduction has no value. Either remove the row or label it clearly as not yet quantified.

---

## 8. Step seven: polish

- **Consistent theme** — **View → Themes** → pick one. Do it once, at the end.
- **Titles** — every visual gets a title stating what it shows *and its filter*: "Monthly GMV — delivered orders only".
- **Currency** — confirm `R$` throughout. Values are Brazilian reais; a reader assuming dollars misreads the business by a factor of five.
- **Page names** — double-click the tabs at the bottom and rename them.
- **Save** as `olist_revenue_intelligence.pbix`.

Add one text box on Page 1 that states the limits plainly:

> Delivered orders only. GMV is product sales plus freight — not profit; this data contains no costs or margins. Payment value is a separate settlement measure and is deliberately excluded. Final periods are incomplete due to the extract boundary.

---

## 9. Verification checkpoints

Check these as you go. If one is off, stop and fix it before continuing — errors compound, and a wrong relationship found at Page 5 means rebuilding Pages 1–4.

| Checkpoint | Expected | If wrong |
|---|---|---|
| `[GMV]` total | R$15,419,773.75 | Delivered filter missing, or item/order grain mixed |
| `[Delivered Orders]` | 96,478 | Status filter missing (99,441 = you have all statuses) |
| `[AOV]` | R$159.83 | Follows from the two above |
| `[Item GMV]` = `[GMV]` | Both R$15.42M | Relationship 4 wrong or inactive |
| `[Product Sales]` + `[Freight]` | R$13.22M + R$2.20M = R$15.42M | Column mapping error |
| `[Customers]` | 93,358 | You counted `dim_customer` (99,441) instead of segments |
| `[Repeat Rate]` | 3.0% | Check the `>= 2` in `Repeat Customers` |
| `[Late Delivery Rate]` | 8.1% | Blanks not excluded from the denominator |
| `[Avg Review Score]` | 4.16 | — |
| `[Backtest WAPE %]` | 27.7% | Blank `actual` rows leaking into the calculation |
| Segment slicer moves `[GMV]` | Card changes | **Relationship 7 is backwards — Section 5.2** |
| Champions GMV | R$4,449,285 | — |
| SP GMV | R$5,769,703 | — |

---

## 10. Troubleshooting

**"Column not found" when writing a measure.** Power BI is case-sensitive about table and column names. Type the first two letters and pick from the autocomplete list rather than typing names out.

**A card shows a huge meaningless number.** You dragged a column instead of a measure, and Power BI summed it. Check whether the field in the well has a Σ symbol next to it.

**Every row of a table shows the same total.** No relationship connects the table you are grouping by to the table you are measuring. Go to Model view and look for a missing line.

**A visual shows blank.** Usually a filter conflict — an order-status filter combined with a slicer on non-delivered data. Check the Filters pane for filters set at visual, page, *and* report level; report-level filters are easy to forget.

**Dates show as text, or the axis sorts wrongly.** The locale was not set before import (Section 2.1). Fix the setting and reload.

**"Ambiguous path between tables."** You created a relationship loop. Every pair of tables must have exactly one path between them. This is what happens if you relate `fact_revenue_opportunities` — leave it disconnected.

**Performance is slow.** `fact_order_items` is 112,650 rows and `fact_customer_segments` is 93,358 — small for Power BI, so slowness is almost always a scatter chart plotting every point. Apply a Top N filter.

---

## 11. What this model deliberately will not do

Worth knowing before someone asks you for it:

- **No profit or margin.** The data has no costs. Nothing on any page should be labelled profit.
- **No price elasticity or causal uplift.** There is no controlled price variation, so "if we cut prices by X" is unanswerable here.
- **Payment value is not GMV.** They differ for 380 orders due to vouchers, installments, and rounding. GMV comes from order items. Keeping payment value out of the model is intentional — do not add it as an alternative revenue measure.
- **Forecasts are national and 28 days.** Category-level or state-level forecasts were not validated and should not be inferred by slicing the forecast table.
- **The final weeks are incomplete.** Right-censoring, not decline. Label it wherever it appears.

---

## Quick reference

| Table | Rows | Role |
|---|---:|---|
| `fact_orders` | 99,441 | One row per order |
| `fact_order_items` | 112,650 | One row per order line |
| `fact_customer_segments` | 93,358 | One row per customer — acts as a dimension |
| `fact_forecasts` | 56 | 28 backtest + 28 future days |
| `fact_revenue_opportunities` | 1,388 | Category × state — disconnected |
| `fact_scenarios` | 4 | Assumptions — disconnected |
| `dim_customer` | 99,441 | Customer per order, with city and state |
| `dim_product` | 32,951 | Product with English category |
| `dim_seller` | 3,095 | Seller with city and state |
| `dim_date` | 852 | Created in DAX, 2016-09-01 to 2018-12-31 |

Metric definitions: `docs/metric_definitions.md`. Data quality caveats: `docs/data_quality.md`. Forecast method and results: `docs/forecasting_methodology.md` and `docs/forecasting_results.md`.
