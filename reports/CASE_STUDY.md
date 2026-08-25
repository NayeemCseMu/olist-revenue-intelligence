# Olist Revenue Intelligence — Case Study

**Role:** sole analyst · **Duration:** end-to-end build · **Stack:** Python, SQL (SQLite), Tableau / Power BI

An end-to-end analytics project on 99,441 orders from Olist, a Brazilian e-commerce
marketplace. It moves raw CSVs through cleaning, a relational warehouse, validated SQL
analytics, customer segmentation, and a backtested demand forecast, ending in a
dashboard mart built for business use.

The analytical spine of the project is not the modelling. It is **knowing which
questions this data can and cannot answer**, and refusing the ones it cannot.

---

## 1. Business problem

Olist connects small Brazilian sellers to large marketplaces. Management questions:

1. Where does revenue actually come from, and how concentrated is it?
2. Which customers are worth retaining, and how many come back?
3. Does operational performance — delivery speed, freight cost — affect customer satisfaction?
4. Can near-term demand be forecast well enough to plan against?
5. Where should commercial attention go next?

## 2. Data

Nine public relational tables, Sep 2016 – Oct 2018: orders, order items, payments,
reviews, customers, sellers, products, geolocation, and a category translation.

| Scope | Value |
|---|---|
| Orders | 99,441 (96,478 delivered) |
| Order lines | 112,650 |
| Unique delivered customers | 93,358 |
| Sellers | 3,095 |
| Product categories | 74 |
| States covered | 27 |

## 3. Approach

```
Raw CSVs  →  analysis.ipynb        cleaning, feature engineering, EDA
          →  SQLite (olist.db)     10 tables, 2 derived grains
          →  src/validation.py     23 data-quality checks
          →  sql/ + src/           analytics, RFM, forecasting, opportunity scoring
          →  outputs/ + mart       figures, tables, BI-ready star schema
```

Two derived tables carry the analysis: `master_orders` at order grain and
`order_items_full` at line grain. Keeping both, rather than flattening to one, is what
lets order-level revenue and item-level category revenue reconcile to the same total —
a check the project uses repeatedly.

### Data quality: validate, don't clean silently

The validation layer is deliberately **read-only**. It counts problems and records them;
it never deletes or clips. Findings:

| Check | Rows | Decision |
|---|---:|---|
| Duplicate keys, orphan joins, negative prices | 0 | — |
| Late deliveries | 7,827 | A real business outcome, not an error. Retained. |
| Carrier handoff before approval | 1,359 | Source timestamp anomaly. Retained, flagged, excluded only from duration averages. |
| Payment ≠ item total (>R$0.01) | 380 | Vouchers, instalments, rounding. Retained; payment value never substituted for GMV. |
| Orders with multiple reviews | 547 | Latest answered review used at order grain. |

The judgement that matters here: a late delivery is not dirty data. Clipping the 1,359
negative shipping durations would have produced tidier averages and hidden a real
source-system problem.

## 4. Findings

### Revenue is extremely concentrated

![Executive overview](../outputs/figures/fig_01_executive_overview.png)

R$15.42M delivered GMV across 96,478 orders; average order value R$159.83. Growth
flattens through 2018 after a steep 2017 ramp.

![Revenue concentration](../outputs/figures/fig_02_revenue_concentration.png)

The top 10 of 74 categories carry 62% of revenue, and São Paulo state alone carries
37%. Any growth plan that ignores this concentration is planning against the wrong
denominator.

### The repeat rate is 3%

![RFM segments](../outputs/figures/fig_03_rfm_segments.png)

Only **3.0%** of customers ever place a second delivered order. RFM segmentation splits
the base into four groups; Champions are 16% of customers and 29% of revenue.

This is the finding that reframes the others. A conventional read of the RFM chart is
"invest in retention". But with a 3% repeat rate, this marketplace does not currently
behave like a retention business at all — and the segmentation is built almost entirely
from single-purchase customers, which limits how much the "Loyal" and "Champions"
labels can bear. The honest recommendation is to treat retention as a hypothesis to be
tested, not a strategy the data already supports.

A K-means comparison was run as a diagnostic. It selected k=2 with a silhouette of
0.70 — a degenerate split that carried less business meaning than the transparent
quartile rules. **The quartile RFM was kept and the clustering reported as a negative
result** rather than dropped from the record.

### Late delivery is strongly associated with bad reviews

![Delivery and reviews](../outputs/figures/fig_05_delivery_reviews.png)

Mean review falls from 4.48 (delivered within 3 days) to 2.38 (31–45 days). Split by
whether the order beat its estimated date:

| | Mean review | Negative review rate (≤2) |
|---|---:|---:|
| On time (88,163 orders) | 4.29 | 9.2% |
| Late (7,661 orders) | 2.57 | **54.1%** |

A late delivery raises the chance of a negative review roughly sixfold. This is an
association measured on observational data — no experiment assigns delivery speed — but
the effect size and monotone dose-response make it the most actionable operational
finding in the project.

### Demand is forecastable at aggregate level only

![Forecast](../outputs/figures/fig_04_forecast.png)

Five models were benchmarked on daily delivered product sales with three rolling 28-day
validation origins, then scored once on an untouched 28-day test window.

| Model | Validation WAPE |
|---|---:|
| **SARIMA(1,1,1)×(1,0,1,7)** | **25.80%** |
| Holt-Winters | 26.15% |
| Seasonal naive | 28.73% |
| Gradient boosting with lags | 29.78% |
| Naive | 37.69% |

SARIMA won, but by 0.35 WAPE points — inside noise. Fold-level results show why the
ranking is fragile: every model degrades sharply on the May 2018 fold (SARIMA 47%) and
performs well on the other two (14%, 17%). The mean is dominated by one volatile
period. Test WAPE was 27.72%, close to validation.

Three decisions did the real work here:

- **Right-censoring was handled explicitly.** Delivered status takes time to appear, so
  the final 29 purchase dates collapse artificially — the last day holds R$1.5k against
  R$798k across the prior 28. Those days were excluded from the modelling target rather
  than modelled as a crash.
- **Leakage was engineered out.** Every lag and rolling feature is shifted by one day,
  so a row dated *t* sees nothing newer than *t−1*.
- **The gradient-boosting model lost, and that was reported.** It ranked fourth. The
  simplest seasonal methods beat it on a short, noisy series.

A ~28% error means this forecast supports aggregate planning and monitoring. It does
not support daily operational commitments, and it is stated that way on the dashboard.

### Opportunity framework

![Opportunity matrix](../outputs/figures/fig_06_opportunity_matrix.png)

A transparent weighted score ranks 1,388 category × state cells on GMV, order volume,
AOV, review quality, late rate and freight burden. Restricted to cells with 30+ orders,
the top opportunities are musical instruments (SP), small appliances (SP) and
computers (SP).

The volume floor matters: because the score uses percentile ranks, a cell with a single
order can post a high score on nothing at all. The unfiltered table's first row is a
one-order, one-star, late cell scoring 41.6. **The threshold is applied and stated, not
buried.**

## 5. What this project deliberately does not claim

The data has no costs, margins, inventory, marketing exposure, returns economics, or
controlled price variation. Therefore:

- **No profit.** No metric anywhere is labelled profit or margin.
- **No elasticity or causal uplift.** "If we cut price by X" is unanswerable here.
- **Payment value is not GMV.** They differ for 380 orders. GMV is computed from order
  items; payment value is kept as a separate settlement measure and excluded from the
  BI mart on purpose.
- **Scenarios are arithmetic, not predictions.** The scenario table applies stated
  percentage assumptions and says so. One row — a freight-reduction case — is an
  unquantified placeholder and is labelled as such rather than shown as a zero-value
  finding.
- **Forecasts are national and 28 days.** Category and state forecasts were never
  validated, so slicing the forecast by category would produce numbers that mean nothing.

## 6. Limitations

- Two years of history, one marketplace, one country. No seasonality beyond a single
  annual cycle.
- Reviews are self-selected; unreviewed orders (768) are not missing at random.
- RFM is built on a base that is 97% single-purchase, which limits its interpretive weight.
- The May 2018 validation fold overlaps a national trucker strike. That is a plausible
  explanation for the degradation, but the project has no external event data to confirm
  it, so it is flagged rather than asserted.

## 7. Next steps

1. Quantify the freight-reduction scenario properly instead of leaving a placeholder.
2. Test whether category-level forecasting is viable above a volume threshold.
3. Bring in seller-side operational data to separate carrier effects from seller effects
   in the late-delivery finding.
4. Treat the 3% repeat rate as the primary business question — it is the largest
   unexplained fact in the dataset.

## 8. Reproduce

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
# place the nine Olist CSVs in data/ (see README for the Kaggle source)
jupyter nbconvert --execute --to notebook --inplace analysis.ipynb
python src/validation.py
python src/run_sql_analytics.py && python src/validate_sql_results.py
python src/customer_analytics.py
python src/forecasting.py
python src/optimization.py
python src/portfolio_figures.py
```

Every figure in this case study regenerates from that sequence. Metric definitions are
in `docs/metric_definitions.md`; the data-quality audit is `docs/data_quality.md`;
forecast method and results are in `docs/forecasting_methodology.md` and
`docs/forecasting_results.md`.
