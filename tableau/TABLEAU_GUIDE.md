# Building the Olist Report in Tableau Public — A Beginner's Walkthrough

Tableau Public is free, runs natively on macOS, and needs no Windows VM. This guide takes you from the CSV files to a finished five-dashboard report, assuming you have never opened Tableau before.

The data files live in the `powerbi/` folder. Despite the folder name they are plain CSVs with no Power BI specifics in them — Tableau reads them identically. The folder is named for the tool it was originally built for, nothing more.

Work through it in order. Sections 1–5 build the foundation.

---

## 0. Before you start: the one real catch

Tableau Public is free because **everything you publish to it is public**. Workbooks saved to your Tableau Public profile are visible on the open web and can be downloaded, with their data, by anyone who finds them.

For this project that is fine — Olist released this dataset publicly on Kaggle, so you are not exposing anything confidential. But form the habit now: never put client data, salary data, or anything under NDA into Tableau Public. That mistake is common and career-damaging.

You can mark a workbook "hidden from profile", but it stays reachable by direct URL. Hidden is not private.

**Saving locally.** Recent versions of Tableau Desktop Public Edition let you save a local `.twbx` file via **File → Save As**. If your version only offers "Save to Tableau Public", you are on an older build — update from public.tableau.com. Check this before you invest hours in a workbook.

**Row limit:** 15 million rows per data source. Your largest table is 112,650, so this is not a constraint.

### Install

1. Go to `public.tableau.com`, click **Create a Viz** or the download link, and get **Tableau Desktop Public Edition** for macOS.
2. Install and open it. You will be asked to create a free Tableau Public account — you need one to save, and a `gmail.com` address works fine here (unlike Power BI's free tier).

---

## 1. The ten-minute mental model

Tableau thinks differently from Excel and differently from Power BI. Four ideas carry most of the weight.

### 1.1 Dimensions and measures

When you connect data, Tableau sorts every field into two buckets in the left-hand **Data pane**:

- **Dimensions** (blue) — things you slice *by*. Categories, states, dates, ids.
- **Measures** (green) — things you aggregate. Values, counts, scores.

Tableau guesses from data type: text becomes a dimension, numbers become measures. It guesses wrong often enough that you must check. `review_score` will land in Measures, which is right. `order_item_id` will also land in Measures, which is wrong — it is a line number, not a quantity. Drag it up to Dimensions.

**Blue versus green means discrete versus continuous**, and it controls the shape of your chart. Blue fields make headers and separate panes; green fields make continuous axes. A date as blue gives you discrete month labels; the same date as green gives you a continuous timeline. You will toggle between them constantly by right-clicking a field on a shelf.

### 1.2 Worksheets and dashboards

- A **worksheet** is one chart. One chart only.
- A **dashboard** assembles worksheets onto a page.

This is the biggest structural difference from Power BI, where you drop many visuals directly onto a page. In Tableau you build each chart in its own worksheet tab first, then arrange them. Five dashboards means roughly twenty worksheets. That feels tedious at first; it pays off because every chart is independently reusable.

New worksheet: the tab icon at the bottom of the window. New dashboard: the icon next to it.

### 1.3 Relationships, not joins

This is the concept that matters most for getting correct numbers.

Tableau has two layers in the data source:

- The **logical layer** (what you see first) — tables connected by **relationships**, drawn as flexible "noodles". Tableau keeps each table at its own grain and works out the right aggregation per chart.
- The **physical layer** (reached by double-clicking a table) — tables combined by **joins**, which physically merge rows.

**Use relationships. Do not use joins here.**

Here is why it matters concretely. If you join `fact_orders` to `fact_order_items`, an order with three items becomes three rows, and `order_total_value` gets counted three times. Your GMV inflates by millions and nothing warns you. With a relationship, Tableau keeps orders at order grain and items at item grain, and each measure aggregates correctly from its own table.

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

    DD ---|date| FO
    DD ---|date| FF
    DC ---|customer_id| FO
    FCS ---|customer_unique_id| DC
    FO ---|order_id| FOI
    DP ---|product_id| FOI
    DS ---|seller_id| FOI
```

The lines have no arrows, and that is deliberate. Unlike Power BI, Tableau relationships have no filter direction — filtering flows both ways automatically. **This removes the single most error-prone part of the Power BI build**, where the `fact_customer_segments` link has to point backwards or the RFM slicer silently fails. In Tableau you just connect the two and it works.

### 1.4 Aggregation happens in the view

In Power BI you write a measure that carries its own aggregation. In Tableau, you drop a field into a chart and *the chart* decides the aggregation — `SUM` by default, changeable by right-clicking.

So `SUM([order_total_value])` in a calculated field is explicit, but dragging `order_total_value` onto Rows also gives you a sum. Calculated fields exist for logic that a default aggregation cannot express: conditionals, ratios, level-of-detail work.

---

## 2. Step one: connect the data

### 2.1 The main data source

1. Open Tableau. On the start page, under **Connect → To a File**, click **Text file**.
2. Navigate to your `powerbi/` folder and open `fact_orders.csv`.
3. You land on the **Data Source** tab. `fact_orders` sits on the canvas, and the left panel lists every other file in that folder.

Rename the data source now — double-click "fact_orders" at the top of the window and call it **Olist Star**. Default names get confusing once you have three sources.

### 2.2 Build the relationships

Drag files from the left panel onto the canvas one at a time. Each time you drop one, Tableau opens a dialog asking which fields link the two tables. Order matters for clarity, so follow this sequence:

| # | Drag this | Drop it onto | Link on |
|---|---|---|---|
| 1 | `dim_customer` | `fact_orders` | `customer_id` = `customer_id` |
| 2 | `fact_order_items` | `fact_orders` | `order_id` = `order_id` |
| 3 | `dim_product` | `fact_order_items` | `product_id` = `product_id` |
| 4 | `dim_seller` | `fact_order_items` | `seller_id` = `seller_id` |
| 5 | `fact_customer_segments` | `dim_customer` | `customer_unique_id` = `customer_unique_id` |
| 6 | `dim_date` | `fact_orders` | *see below* |
| 7 | `fact_forecasts` | `dim_date` | `date` = `date` |

**Relationship 6 needs a calculation.** `dim_date[date]` is a date, but `fact_orders[order_purchase_timestamp]` is a date *and time*. Matching them directly finds nothing, because `2017-10-02 10:56:33` does not equal `2017-10-02`.

In the relationship dialog, on the `fact_orders` side, open the field dropdown and choose **Create Relationship Calculation**. Enter:

```
DATE([order_purchase_timestamp])
```

Set the `dim_date` side to `date`. Now they match.

### 2.3 Cardinality settings

Click any relationship noodle and you will see **Performance Options** with two settings. Tableau defaults to **Many-to-many** and **Some records match**.

**Leave the defaults.** They are always correct — they are just not always fastest. At this data size the speed difference is imperceptible, and a wrong cardinality setting produces wrong numbers silently. Come back to tune this only if something feels slow.

### 2.4 The two disconnected tables

`fact_revenue_opportunities` and `fact_scenarios` do **not** belong in this data source. They are pre-aggregated at their own grain — category-and-state, and one-row-per-assumption — and relating them would create ambiguity.

In Tableau, every table in one data source must connect to the others. So these get their own sources:

1. **Data → New Data Source → Text file →** `fact_revenue_opportunities.csv`. Rename it **Opportunities**.
2. Repeat for `fact_scenarios.csv`. Rename it **Scenarios**.

You now have three data sources, switchable at the top of the Data pane. Worksheets built on one cannot cross-filter another without extra work — which is exactly the intended separation.

### 2.5 Extract

Tableau Public requires an **extract** (a `.hyper` file) rather than a live connection. Tableau usually converts automatically. If you see a Live/Extract toggle on the Data Source tab, select **Extract**. It will build when you first save.

---

## 3. Step two: check field types

Go to the **Data Source** tab and look at the small icon above each column header. Click any that are wrong.

**`fact_orders`**
- `order_purchase_timestamp` → **Date & Time**
- `order_total_value`, `items_price_total`, `freight_value_total`, `review_score` → **Number (decimal)**
- `is_late` → **Number (decimal)** — leave it numeric; the nulls matter
- `order_id`, `customer_id`, `order_status` → **String**

**`fact_forecasts`**
- `date` → **Date**
- `actual`, `forecast`, `lower_bound`, `upper_bound` → **Number (decimal)**
- `model`, `period_type` → **String**

**`dim_date`**
- `date` → **Date**; `year`, `month_number`, `day_of_week_number` → **Number (whole)**; the rest **String**

**`fact_customer_segments`**
- `recency_days`, `frequency`, `rfm_score`, `kmeans_cluster` → **Number (whole)**
- `monetary_gmv` → **Number (decimal)**
- `first_purchase`, `last_purchase` → **Date & Time**

Then move to a worksheet and fix Tableau's dimension/measure guesses. Drag these from Measures **up** into Dimensions:

`order_item_id`, `r_score`, `f_score`, `m_score`, `rfm_score`, `kmeans_cluster`, `month_number`, `day_of_week_number`, `year`

They are labels and rankings, not quantities. Summing an RFM score is meaningless.

> **Blanks are meaningful — do not fill them.** `review_score` is null for 768 orders never reviewed. `is_late` is null for 2,965 orders never delivered. `actual` is null for the 28 future forecast rows. In each case null means "not applicable". Replacing them with zero would understate your late-delivery rate and draw a false flat line across your forecast chart.

> **Field names:** depending on version, Tableau may leave headers as `order_total_value` or tidy them to `Order Total Value`. The formulas below use the raw form. If yours look different, match what the Data pane shows — the formula editor autocompletes as you type, so start typing and pick from the list.

---

## 4. Step three: create the calculated fields

In any worksheet: right-click empty space in the Data pane → **Create Calculated Field**. Name it, paste the formula, click OK.

Make sure the **Olist Star** source is selected for everything in 4.1 to 4.5.

### 4.1 Core revenue

Every revenue figure in this project means *delivered orders only*, per `docs/metric_definitions.md`. That rule is built into each field rather than left to whoever makes the chart.

**GMV**
```
SUM(IF [order_status] = "delivered" THEN [order_total_value] END)
```

**Delivered Orders**
```
COUNTD(IF [order_status] = "delivered" THEN [order_id] END)
```

**Product Sales**
```
SUM(IF [order_status] = "delivered" THEN [items_price_total] END)
```

**Freight**
```
SUM(IF [order_status] = "delivered" THEN [freight_value_total] END)
```

**AOV**
```
[GMV] / [Delivered Orders]
```

The pattern `IF ... THEN ... END` with no `ELSE` returns null for non-matching rows, and `SUM` ignores nulls. That is how you filter inside a calculation without touching the worksheet's filters — the Tableau equivalent of Power BI's `CALCULATE`.

### 4.2 Item-level GMV

Product categories live at item grain, not order grain. This field spans both tables, which the relationship makes legal:

```
SUM(IF [order_status] = "delivered" THEN [price] + [freight_value] END)
```

Name it **Item GMV**.

**`Item GMV` and `GMV` must produce the same grand total: R$15,419,773.75.** They get there by different routes — one through order aggregates, one through item lines. If they disagree, you used a join somewhere instead of a relationship. Build both and compare; it is the fastest way to catch the most damaging error in the whole build.

### 4.3 Operations

**Late Delivery Rate**
```
SUM(IF [order_status] = "delivered" AND [is_late] = 1 THEN 1 END)
/
SUM(IF [order_status] = "delivered" AND NOT ISNULL([is_late]) THEN 1 END)
```

The denominator explicitly excludes nulls. Orders that were never delivered have no late/on-time status, and counting them as on-time would understate the rate.

**Avg Review Score**
```
AVG(IF [order_status] = "delivered" THEN [review_score] END)
```

### 4.4 Customers

**Customers**
```
COUNTD([customer_unique_id])
```

**Repeat Customers**
```
COUNTD(IF [frequency] >= 2 THEN [customer_unique_id] END)
```

**Repeat Rate**
```
[Repeat Customers] / [Customers]
```

**Customer GMV**
```
SUM([monetary_gmv])
```

### 4.5 Forecasting

**Forecast Actual** → `SUM([actual])`
**Forecast** → `SUM([forecast])`
**Forecast Lower** → `SUM([lower_bound])`
**Forecast Upper** → `SUM([upper_bound])`

**Backtest WAPE**
```
SUM(IF NOT ISNULL([actual]) THEN ABS([actual] - [forecast]) END)
/
SUM(IF NOT ISNULL([actual]) THEN ABS([actual]) END)
```

This rebuilds the accuracy metric from scratch inside Tableau. **It should return 27.72%**, matching `outputs/tables/forecast_test_metrics.csv`. Watching your dashboard independently reproduce the Python result is the strongest evidence your model is wired correctly.

> **Do not use Tableau's built-in forecast.** The Analytics pane offers **Forecast**, which applies its own exponential smoothing. It is untested against this series, has not been backtested, and would quietly contradict the validated SARIMA numbers in `docs/forecasting_results.md`. Your forecast is already computed; Tableau's job here is to display it.

### 4.6 Opportunities

Switch the Data pane to the **Opportunities** source first, or these will not find their fields.

**Opportunity GMV** → `SUM([gmv])`
**Avg Opportunity Score** → `AVG([opportunity_score])`
**Avg Freight Burden** → `AVG([freight_burden])`
**Avg Opportunity Late Rate** → `AVG([late_rate])`

Note that `Avg Opportunity Late Rate` is a *different* number from `Late Delivery Rate` in 4.3. That one is computed from raw orders; this one averages pre-aggregated per-cell rates. An average of rates is not a rate of totals. Keep them apart and never put them on one chart.

### 4.7 Formatting

Right-click each field → **Default Properties → Number Format**:

- `GMV`, `Product Sales`, `Freight`, `AOV`, `Customer GMV`, `Opportunity GMV`, all forecast fields → **Currency (Custom)**, 0 decimals, prefix `R$`
- `Late Delivery Rate`, `Repeat Rate`, `Backtest WAPE` → **Percentage**, 1 decimal
- `Delivered Orders`, `Customers` → **Number (Custom)**, 0 decimals, thousands separator on
- `Avg Review Score` → 2 decimals

The currency prefix is not cosmetic. These are Brazilian reais; a reader who assumes dollars misreads the business by roughly a factor of five.

---

## 5. Step four: build the worksheets

General method: drag a dimension to **Columns**, a measure to **Rows**, then adjust with the **Marks** card (which controls colour, size, label, and mark type). The **Show Me** panel top-right suggests chart types — useful while learning, but build manually once you can, because Show Me makes silent choices.

### KPI worksheets (five of them)

Each KPI card is its own worksheet. For each:

1. New worksheet, name it after the metric.
2. Drag the measure onto **Text** on the Marks card.
3. **Format → Font**, size 28–36, bold.
4. Hide the title (right-click the tab area → uncheck Show Title) — you will label them on the dashboard.

| Worksheet | Field | Expected |
|---|---|---|
| KPI GMV | `GMV` | R$15,419,774 |
| KPI Orders | `Delivered Orders` | 96,478 |
| KPI AOV | `AOV` | R$160 |
| KPI Review | `Avg Review Score` | 4.16 |
| KPI Late Rate | `Late Delivery Rate` | 8.1% |
| KPI Repeat Rate | `Repeat Rate` | 3.0% |

That last one is the most interesting number in the project: **3%**. This marketplace has almost no repeat purchasing.

### Monthly GMV trend

1. New worksheet. Drag `date` (from `dim_date`) to **Columns**.
2. It defaults to `YEAR(date)`. Click its dropdown → choose the **second** `Month` option — the one in the lower group, which gives continuous month rather than "all Januaries combined".
3. Drag `GMV` to **Rows**.

You will see revenue climb from near zero in late 2016 and then fall off a cliff at the right edge. **That cliff is not a business event.** It is the data extract ending, with recent orders not yet marked delivered. Add a caption saying so — an unexplained collapse on your front page destroys trust faster than anything else on it.

To add month-over-month growth: right-click the `GMV` pill on Rows → **Quick Table Calculation → Percent Difference**. Tableau computes it across the axis with no formula needed. Undo it afterwards, or duplicate the sheet first.

### GMV by category

1. Drag `product_category_name_english` to **Rows**, `Item GMV` to **Columns**.
2. Sort descending: hover the axis and click the sort icon, or right-click the dimension → Sort → Descending by `Item GMV`.
3. Limit to ten: right-click `product_category_name_english` → **Filter → Top tab → By field → Top 10 by Item GMV (Sum)**.

Expected top row: `health_beauty` at R$1,412,090, then `watches_gifts`, `bed_bath_table`, `sports_leisure`, `computers_accessories`.

### GMV by state

Same construction with `customer_state` on Rows and `GMV` on Columns, Top 10.

Expected: SP at R$5,769,703 across 40,501 orders — about 37% of all revenue from a single state.

> **For a map instead:** right-click `customer_state` → **Geographic Role → State/Province**. Tableau will ask which country to assume; choose Brazil, or set it under **Map → Edit Locations**. Two-letter Brazilian codes are ambiguous, so expect to resolve a few by hand. The bar chart is more reliable and usually easier to read — treat the map as optional polish.

### Product sales versus freight

1. Drag `date` to Columns as continuous Month.
2. Drag `Product Sales` to Rows, then drag `Freight` onto the *same axis* until you see a small ruler icon, and drop. This creates a **Measure Values** stack.
3. Change the mark type to **Area** on the Marks card.

Freight runs at roughly 14% of GMV (R$2.20M of R$15.42M) and shows as a steady band.

### RFM segment summary

1. Drag `rfm_segment` to **Rows**.
2. Drag `Customers` and `Customer GMV` to **Columns**.

Expected — check these carefully:

| Segment | Customers | Historical GMV |
|---|---:|---:|
| Champions | 15,245 | R$4,449,285 |
| Loyal | 31,044 | R$5,987,720 |
| Potential loyalist | 31,949 | R$4,001,694 |
| At risk / low value | 15,120 | R$981,074 |

Champions are 16% of customers and 29% of revenue.

**Test the model now.** Put `rfm_segment` on **Filter** and select only Champions, then check a GMV worksheet. It must change to R$4,449,285. If it does not move, your `fact_customer_segments` relationship did not attach to `dim_customer` — go back to Section 2.2 step 5.

### Recency versus monetary scatter

1. `recency_days` to **Columns**, `monetary_gmv` to **Rows**. Right-click each pill → **Dimension** (so it plots individual customers rather than one summed point).
2. `customer_unique_id` to **Detail** on the Marks card.
3. `rfm_segment` to **Colour**.
4. Add a filter to cap the points — right-click `customer_unique_id` → Filter → Top 5000 by `monetary_gmv`. All 93,358 points will render slowly and read as a smear.

### Actual versus forecast

1. `date` (from `fact_forecasts`) to **Columns**, as continuous **Day**.
2. Drag `Forecast Actual` to Rows, then `Forecast`, `Forecast Lower`, `Forecast Upper` onto the same axis to build a Measure Values stack.
3. `Measure Names` will appear on Colour, giving four lines.
4. On the Marks card, set `Forecast Lower` and `Forecast Upper` to a lighter colour and dashed style so the point forecast dominates.

Read what it shows: actuals cover 4–31 July and then stop. Forecast runs through both the July backtest window (where you can judge accuracy) and the August horizon (where there is nothing to compare). The bounds are the 90% empirical interval.

Add `period_type` to **Filter** and show it on the dashboard so users can switch between Backtest and Future.

### Opportunity matrix

Switch to the **Opportunities** data source.

1. `Avg Freight Burden` to **Columns**, `Avg Opportunity Late Rate` to **Rows**.
2. `category` to **Detail**, `opportunity_type` to **Colour**, `Opportunity GMV` to **Size**.
3. Marks type: **Circle**.

Read it bottom-left: low freight burden, low late rate, big bubble — already earning well without operational drag. Top-right with a big bubble is the more actionable finding: real revenue held back by delivery and freight problems you could fix.

### Top opportunities table

1. `category`, `customer_state`, `opportunity_type` to **Rows**.
2. `orders`, `gmv`, `opportunity_score` to **Columns** (or use Measure Values for a compact table).
3. Sort descending by `opportunity_score`.
4. **Add a filter: `orders` ≥ 30.**

That filter is not optional. The scoring formula uses percentile ranks, so a category-state pair with a *single* order can post a high score on nothing at all. The first row of the raw file is `agro_industry_and_commerce` in AL — one order, review score 1.0, delivered late — scoring 41.6. Without a volume floor this table recommends noise.

### Scenarios table

Switch to the **Scenarios** source. `scenario` and `assumption` to Rows, `projected_gmv` and `incremental_gmv` to Columns.

Two warnings belong on this sheet. First, scenarios are arithmetic assumptions, not causal predictions — a 5% AOV increase is not achievable by deciding to have one. Second, the "Freight burden reduction 10%" row shows **zero** incremental GMV because it is an unimplemented placeholder in `src/optimization.py`, not a finding that freight reduction is worthless. Either filter the row out or label it clearly.

---

## 6. Step five: assemble the dashboards

Click the **New Dashboard** icon at the bottom. Set **Size** to *Automatic* in the left panel so it adapts to screen width.

Drag worksheets from the left panel onto the canvas. Use **Horizontal** and **Vertical** layout containers (also in the left panel) to group things — dragging sheets in loosely makes them nearly impossible to realign later. Put your KPI cards inside one Horizontal container.

| Dashboard | Contents |
|---|---|
| **1. Executive Overview** | Five KPI cards in a row, monthly GMV trend below, repeat-rate card, a Year filter |
| **2. Revenue Intelligence** | GMV by category, GMV by state, product sales vs freight, MoM growth |
| **3. Customer Intelligence** | Segment summary table, segment filter, recency/monetary scatter |
| **4. Forecasting** | Actual vs forecast chart, Backtest WAPE card, `period_type` filter |
| **5. Revenue Opportunities** | Opportunity matrix, top opportunities table, scenarios table |

### Make filters apply across a dashboard

By default a filter affects only its own worksheet. To widen it: click the filter card → its dropdown → **Apply to Worksheets → All Using This Data Source**.

That last phrase is the catch. Dashboard 5 uses the Opportunities and Scenarios sources, so filters from Dashboards 1–4 will never reach it. That is the intended design, matching how these tables were deliberately left disconnected.

### Click-to-filter

Select a worksheet on the dashboard, click the small funnel icon in its top-right corner, and it becomes an interactive filter — clicking a category bar filters everything else on the dashboard. Cheap to add and it makes the report feel alive.

### Required label on Dashboard 4

Drag a **Text** object onto the forecasting dashboard and write:

> August values are forecast, not realized revenue. Model: SARIMA(1,1,1)x(1,0,1,7). Test WAPE 27.7% — suitable for aggregate planning, not daily commitments.

Not optional decoration. Someone will screenshot this dashboard, and the screenshot needs to carry its own caveat.

### Required label on Dashboard 1

> Delivered orders only. GMV is product sales plus freight — not profit; this data contains no costs or margins. Payment value is a separate settlement measure and is deliberately excluded. Final periods are incomplete due to the extract boundary.

---

## 7. Verification checkpoints

Check these as you go. Fix any mismatch before continuing — a wrong relationship found at Dashboard 5 means rebuilding the four before it.

| Checkpoint | Expected | If wrong |
|---|---|---|
| `GMV` | R$15,419,773.75 | Delivered condition missing, or you used a join |
| `Delivered Orders` | 96,478 | Status condition missing (99,441 = all statuses) |
| `AOV` | R$159.83 | Follows from the two above |
| `Item GMV` = `GMV` | Both R$15.42M | **You joined instead of related — Section 1.3** |
| `Product Sales` + `Freight` | R$13.22M + R$2.20M = R$15.42M | Field mapping error |
| `Customers` | 93,358 | You counted `dim_customer` (99,441) instead of segments |
| `Repeat Rate` | 3.0% | Check the `>= 2` in Repeat Customers |
| `Late Delivery Rate` | 8.1% | Nulls not excluded from the denominator |
| `Avg Review Score` | 4.16 | — |
| `Backtest WAPE` | 27.7% | Null `actual` rows leaking in |
| Champions filter → GMV | R$4,449,285 | Segments relationship missing |
| SP → GMV | R$5,769,703 | — |
| Top category | health_beauty, R$1,412,090 | — |

---

## 8. Troubleshooting

**GMV is roughly three times too large.** You joined `fact_orders` to `fact_order_items` in the physical layer. Each order was duplicated once per item line. Go to the Data Source tab, remove the join, and rebuild it as a relationship on the logical canvas. This is the single most common serious error in Tableau.

**A measure shows asterisks (`*`).** Multiple values exist where the view expects one. Usually you put a fact-table measure next to a dimension it has no path to.

**A field is missing from the Data pane.** You are looking at the wrong data source. Check the selector at the top of the pane — Olist Star, Opportunities, and Scenarios each show only their own fields.

**Dates group into "January" across all years.** You picked the discrete (blue) month from the upper section of the date dropdown. Choose the continuous (green) one from the lower section.

**A filter does not affect other charts.** Filters are per-worksheet by default. Use **Apply to Worksheets → All Using This Data Source**. If the target chart uses a *different* source, no filter setting will bridge them.

**The scatter is unusably slow.** It is drawing 93,358 marks. Apply the Top N filter from Section 5.

**Numbers change when I add a field to Detail.** Expected Tableau behaviour — adding to Detail changes the level of aggregation. If a total shifts when it should not, you have changed grain rather than just added labels.

**Everything is slow in general.** Confirm you are on an Extract, not Live.

---

## 9. Publishing

**File → Save to Tableau Public**, sign in, name the workbook.

Before you click: reread Section 0. This goes on the open web, with the data. Olist is public data, so this one is safe.

Once published, your workbook gets a URL you can put in a CV or portfolio. In the Tableau Public web editor you can add a description and a thumbnail. For a portfolio piece, use the description to state what the project does and — more impressively to anyone who knows the field — what it deliberately does not claim.

---

## 10. What this report deliberately will not do

Worth knowing before someone asks you for it:

- **No profit or margin.** The data has no costs. Nothing on any dashboard should be labelled profit.
- **No price elasticity or causal uplift.** There is no controlled price variation, so "if we cut prices by X" is unanswerable here.
- **Payment value is not GMV.** They differ for 380 orders due to vouchers, installments, and rounding. GMV comes from order items. Payment value is excluded on purpose — do not add it as an alternative revenue measure.
- **Forecasts are national and 28 days.** Category-level and state-level forecasts were never validated. Slicing the forecast table by category would produce numbers, and they would not mean anything.
- **The final weeks are incomplete.** Right-censoring, not decline. Label it wherever it appears.

---

## Quick reference

| File | Rows | Role |
|---|---:|---|
| `fact_orders.csv` | 99,441 | One row per order |
| `fact_order_items.csv` | 112,650 | One row per order line |
| `fact_customer_segments.csv` | 93,358 | One row per customer — behaves as a dimension |
| `fact_forecasts.csv` | 56 | 28 backtest + 28 future days, split by `period_type` |
| `fact_revenue_opportunities.csv` | 1,388 | Category × state — separate data source |
| `fact_scenarios.csv` | 4 | Assumptions — separate data source |
| `dim_customer.csv` | 99,441 | Customer per order, with city and state |
| `dim_product.csv` | 32,951 | Product with English category |
| `dim_seller.csv` | 3,095 | Seller with city and state |
| `dim_date.csv` | 852 | 2016-09-01 to 2018-12-31 |

All files are in `powerbi/`. Regenerate them with `python src/optimization.py`.

Metric definitions: `docs/metric_definitions.md`. Data quality caveats: `docs/data_quality.md`. Forecast method and results: `docs/forecasting_methodology.md` and `docs/forecasting_results.md`. The Power BI equivalent of this guide is `powerbi/POWER_BI_GUIDE.md`.

A pre-built starter workbook, `olist_revenue_intelligence.twb`, is generated by `python src/build_tableau_workbook.py`. It uses a single order-grain extract rather than the star schema above, so it is quicker to open but cannot show product category. See `GENERATED_WORKBOOK.md` for its scope and validation status.
