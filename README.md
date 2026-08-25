# Olist E-Commerce Revenue Intelligence

End-to-end analytics on 99,441 orders from a Brazilian e-commerce marketplace — from raw
CSVs through a relational warehouse and validated SQL analytics to a backtested demand
forecast and a BI-ready dashboard mart.

**[→ Read the full case study](reports/CASE_STUDY.md)**

![Executive overview](outputs/figures/fig_01_executive_overview.png)

---

## Findings at a glance

| | |
|---|---|
| **R$15.42M** delivered GMV across 96,478 orders | AOV R$159.83 |
| **62% of revenue** sits in 10 of 74 categories | São Paulo alone is 37% |
| **3.0% repeat rate** — the base is 97% single-purchase | Champions: 16% of customers, 29% of revenue |
| **Late delivery → 54% negative reviews** vs 9% on time | Mean review 2.57 vs 4.29 |
| **28-day forecast at 27.7% test WAPE** | SARIMA, selected on rolling-origin validation |

## What this project demonstrates

- **Relational modelling** — 10-table SQLite warehouse with two deliberate grains (order and line item) that reconcile to the same revenue total.
- **Read-only data validation** — 23 automated checks that count and classify problems without silently deleting or clipping them.
- **Rigorous forecasting** — five-model benchmark, leakage-safe features, rolling-origin validation, an untouched test window, and explicit handling of right-censored labels.
- **Reporting negative results** — the K-means segmentation and the gradient-boosting forecaster both lost to simpler methods, and both are documented rather than dropped.
- **Stating limits** — no metric is labelled profit, payment value is never substituted for GMV, and scenarios are marked as arithmetic rather than prediction.

## Architecture

```
data/*.csv                 nine raw Olist tables (not redistributed - see below)
   └─ analysis.ipynb       cleaning, feature engineering, EDA
       └─ data/olist.db    SQLite warehouse: 10 tables, 2 derived grains
           ├─ src/validation.py          23 data-quality checks  → docs/data_quality.md
           ├─ sql/*.sql                  9 standalone analytics scripts
           ├─ src/customer_analytics.py  RFM + K-means diagnostic
           ├─ src/forecasting.py         5-model benchmark, rolling origins
           └─ src/optimization.py        opportunity scoring + BI star schema
               └─ powerbi/               dashboard mart (Tableau reads it too)
```

`master_orders` is order grain; `order_items_full` is line-item grain. They must never be
joined without aggregation — doing so multiplies revenue.

## Repository

| Path | Contents |
|---|---|
| `analysis.ipynb` | Cleaning, feature engineering and EDA — provenance for every cleaned export |
| `src/` | Validation, SQL runner, RFM, forecasting, opportunity scoring, figure generation |
| `sql/` | Nine independently executable SQLite analytics scripts |
| `docs/` | Project audit, data-quality report, metric definitions, forecast methodology and results |
| `reports/` | Case study and management report |
| `outputs/` | Figures, result tables, forecasts, SQL exports |
| `powerbi/` | Star-schema mart, data dictionary, and a step-by-step Power BI build guide |
| `tableau/` | Tableau Public build guide, plus a generated starter workbook |

## Building the dashboards

The mart in `powerbi/` is plain CSV and feeds either tool.

- **[Tableau Public guide](tableau/TABLEAU_GUIDE.md)** — runs natively on macOS. Covers relationships vs joins, all calculated fields, five dashboards. A generated starter workbook is described in [GENERATED_WORKBOOK.md](tableau/GENERATED_WORKBOOK.md).
- **[Power BI guide](powerbi/POWER_BI_GUIDE.md)** — Windows only. Covers the star schema, all DAX, five report pages.

Both include verification checkpoints with expected values, so you can confirm the model
is wired correctly as you build rather than discovering an error at the end.

## Reproduce

The nine source CSVs are **not** committed — they exceed GitHub's file limits. Download the
[Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce)
from Kaggle and place the CSVs in `data/`.

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
jupyter nbconvert --execute --to notebook --inplace analysis.ipynb
python src/validation.py
python src/run_sql_analytics.py && python src/validate_sql_results.py
python src/customer_analytics.py
python src/forecasting.py
python src/optimization.py
python src/portfolio_figures.py
```

No absolute paths are used. `src/validate_sql_results.py` asserts that the SQL exports and
independent Python aggregations agree, and fails loudly if they do not.

## Limitations

This dataset has no costs, margins, inventory, marketing exposure, returns economics, or
controlled price variation. It therefore cannot support profit, elasticity, or causal
uplift estimates, and none are claimed. Two years of history from one marketplace in one
country; reviews are self-selected; final calendar periods are incomplete by construction.
Full detail in the [case study](reports/CASE_STUDY.md) and `docs/`.

## Data

[Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce),
released publicly by Olist on Kaggle. ~100k orders, Sep 2016 – Oct 2018.

## Licence

Code is MIT licensed — see [LICENSE](LICENSE). The dataset is subject to its own Kaggle terms.
# olist-revenue-intelligence
