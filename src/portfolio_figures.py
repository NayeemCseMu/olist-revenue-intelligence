"""Publication-quality portfolio figures for the Olist revenue intelligence project.

Palette and mark rules follow the validated categorical default: slots are assigned
in fixed order, never cycled; no chart uses two y-scales; every low-contrast fill
carries a direct label (the documented relief rule).
"""
from __future__ import annotations

import sqlite3
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.ticker import FuncFormatter

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "data" / "olist.db"
FIG = ROOT / "outputs" / "figures"

SURFACE = "#fcfcfb"
INK = "#0b0b0b"
INK_2 = "#52514e"
INK_MUTED = "#8a8983"
GRID = "#e5e4e0"
# Categorical slots in fixed order -- see references/palette.md.
S1, S2, S3, S4 = "#2a78d6", "#eb6834", "#1baf7a", "#eda100"

plt.rcParams.update({
    "figure.facecolor": SURFACE, "axes.facecolor": SURFACE, "savefig.facecolor": SURFACE,
    "font.family": ["Helvetica Neue", "Helvetica", "DejaVu Sans"],
    "text.color": INK, "axes.labelcolor": INK_2, "xtick.color": INK_2, "ytick.color": INK_2,
    "axes.edgecolor": GRID, "axes.linewidth": 0.8, "grid.color": GRID, "grid.linewidth": 0.7,
    "xtick.major.size": 0, "ytick.major.size": 0, "font.size": 10,
})


def strip(ax, x_grid=False):
    """Recessive axes: no box, one faint grid direction only."""
    for side in ("top", "right", "left", "bottom"):
        ax.spines[side].set_visible(False)
    ax.grid(axis="x" if x_grid else "y", alpha=0.9, zorder=0)
    ax.set_axisbelow(True)


def brl(v, _=None):
    if abs(v) >= 1_000_000:
        return f"R${v/1_000_000:.1f}M"
    if abs(v) >= 1_000:
        return f"R${v/1_000:.0f}k"
    return f"R${v:.0f}"


def title(ax, main, sub=None):
    ax.set_title(main, loc="left", fontsize=13, fontweight="bold", color=INK, pad=30 if sub else 8)
    if sub:
        ax.text(0, 1.015, sub, transform=ax.transAxes, fontsize=9.5, color=INK_2, va="bottom")


def q(sql):
    with sqlite3.connect(DB) as c:
        return pd.read_sql_query(sql, c)


# --- Figure 1: executive overview -------------------------------------------------
def fig_executive():
    kpis = q("""SELECT COUNT(*) orders, SUM(order_total_value) gmv,
                SUM(order_total_value)/COUNT(*) aov, AVG(review_score) review
                FROM master_orders WHERE order_status='delivered'""").iloc[0]
    late = q("""SELECT AVG(is_late) r FROM master_orders
                WHERE order_status='delivered' AND is_late IS NOT NULL""").iloc[0].r
    monthly = q("""SELECT substr(order_purchase_timestamp,1,7) ym, SUM(order_total_value) gmv
                   FROM master_orders WHERE order_status='delivered' GROUP BY 1 ORDER BY 1""")

    fig = plt.figure(figsize=(13, 7.2))
    gs = fig.add_gridspec(2, 1, height_ratios=[0.9, 3], hspace=0.45)

    cards = [("Delivered GMV", brl(kpis.gmv)), ("Delivered orders", f"{int(kpis.orders):,}"),
             ("Average order value", f"R${kpis.aov:,.2f}"), ("Mean review score", f"{kpis.review:.2f} / 5"),
             ("Late delivery rate", f"{late:.1%}")]
    axk = fig.add_subplot(gs[0]); axk.axis("off")
    for i, (label, value) in enumerate(cards):
        x = i / len(cards)
        axk.text(x, 0.62, value, fontsize=24, fontweight="bold", color=INK, transform=axk.transAxes)
        axk.text(x, 0.30, label.upper(), fontsize=8.5, color=INK_MUTED, transform=axk.transAxes)
    axk.text(0, 1.28, "Olist marketplace — delivered orders, Sep 2016 to Oct 2018",
             fontsize=15, fontweight="bold", color=INK, transform=axk.transAxes)

    ax = fig.add_subplot(gs[1])
    # Only the final month is partial: purchases late in Aug 2018 had not yet reached
    # delivered status when the extract closed. Earlier months are complete.
    solid = monthly.iloc[:-1]
    ax.plot(solid.ym, solid.gmv, color=S1, linewidth=2, zorder=3)
    ax.plot(monthly.ym.iloc[-2:], monthly.gmv.iloc[-2:], color=S1, linewidth=2,
            linestyle=(0, (2, 2)), zorder=3)
    ax.scatter([len(monthly) - 1], [monthly.gmv.iloc[-1]], s=40, color=SURFACE,
               edgecolor=S1, linewidth=2, zorder=4)
    peak = monthly.gmv.idxmax()
    ax.annotate(f"{brl(monthly.gmv[peak])}\nNov 2017", (peak, monthly.gmv[peak]),
                fontsize=9, color=INK_2, ha="center", xytext=(0, 12),
                textcoords="offset points")
    ax.text(len(monthly) - 1, monthly.gmv.iloc[-1] - 90_000, "partial\nmonth", fontsize=8.5,
            color=INK_MUTED, ha="center", va="top")
    strip(ax)
    ax.set_xlim(-0.6, len(monthly) - 0.2)
    ax.yaxis.set_major_formatter(FuncFormatter(brl))
    ax.set_xticks(range(0, len(monthly), 3))
    ax.set_xticklabels(monthly.ym[::3], fontsize=9)
    title(ax, "Monthly delivered GMV",
          "Growth flattens through 2018 · Aug 2018 is a partial month, shown dashed")
    fig.savefig(FIG / "fig_01_executive_overview.png", dpi=170, bbox_inches="tight")
    plt.close(fig)


# --- Figure 2: where the revenue sits ---------------------------------------------
def fig_concentration():
    cat = q("""SELECT i.product_category_name_english c, SUM(i.price+i.freight_value) gmv
               FROM order_items_full i JOIN master_orders m USING(order_id)
               WHERE m.order_status='delivered' GROUP BY 1 ORDER BY 2 DESC LIMIT 10""")
    st = q("""SELECT customer_state s, SUM(order_total_value) gmv FROM master_orders
              WHERE order_status='delivered' GROUP BY 1 ORDER BY 2 DESC LIMIT 10""")
    total = q("SELECT SUM(order_total_value) g FROM master_orders WHERE order_status='delivered'").iloc[0].g
    n_cat = q("""SELECT COUNT(DISTINCT i.product_category_name_english) n
                 FROM order_items_full i JOIN master_orders m USING(order_id)
                 WHERE m.order_status='delivered'""").iloc[0].n

    fig, axes = plt.subplots(1, 2, figsize=(13.5, 6))
    for ax, data, labels, values, head, sub in (
        (axes[0], cat, cat.c.str.replace("_", " "), cat.gmv, "Top categories by GMV",
         f"Top 10 of {n_cat} categories — {cat.gmv.sum()/total:.0%} of delivered revenue"),
        (axes[1], st, st.s, st.gmv, "Top states by GMV",
         f"São Paulo alone is {st.gmv.iloc[0]/total:.0%} of delivered revenue"),
    ):
        y = range(len(data))[::-1]
        ax.barh(list(y), values, color=S1, height=0.68, zorder=3)
        ax.set_yticks(list(y)); ax.set_yticklabels(labels, fontsize=10)
        for yi, v in zip(y, values):
            ax.text(v + values.max() * 0.015, yi, brl(v), va="center", fontsize=9, color=INK_2)
        strip(ax, x_grid=True)
        ax.set_xlim(0, values.max() * 1.16)
        ax.xaxis.set_major_formatter(FuncFormatter(brl))
        ax.tick_params(axis="x", labelsize=9)
        title(ax, head, sub)
    fig.tight_layout(pad=2.2)
    fig.savefig(FIG / "fig_02_revenue_concentration.png", dpi=170, bbox_inches="tight")
    plt.close(fig)


# --- Figure 3: RFM segments -------------------------------------------------------
def fig_segments():
    seg = pd.read_csv(ROOT / "outputs" / "tables" / "rfm_segment_summary.csv")
    order = ["Champions", "Loyal", "Potential loyalist", "At risk / low value"]
    seg = seg.set_index("rfm_segment").loc[order].reset_index()
    share_c = seg.customers / seg.customers.sum()
    share_g = seg.historical_gmv / seg.historical_gmv.sum()

    fig, axes = plt.subplots(1, 2, figsize=(13.5, 5.4))
    y = list(range(len(seg)))[::-1]
    for ax, vals, shares, head, fmt in (
        (axes[0], seg.customers, share_c, "Customers", lambda v: f"{int(v):,}"),
        (axes[1], seg.historical_gmv, share_g, "Historical delivered GMV", brl),
    ):
        ax.barh(y, vals, color=S1, height=0.62, zorder=3)
        ax.set_yticks(y); ax.set_yticklabels(seg.rfm_segment, fontsize=10)
        for yi, v, s in zip(y, vals, shares):
            ax.text(v + vals.max() * 0.015, yi, f"{fmt(v)}   {s:.0%}", va="center", fontsize=9, color=INK_2)
        strip(ax, x_grid=True)
        ax.grid(False)  # every bar is directly labelled; gridlines add nothing
        ax.set_xlim(0, vals.max() * 1.28)
        ax.set_xticks([])
        title(ax, head)
    fig.suptitle("RFM segments — Champions are 16% of customers and 29% of revenue",
                 x=0.008, y=1.03, ha="left", fontsize=14, fontweight="bold", color=INK)
    fig.tight_layout(pad=2.2)
    fig.savefig(FIG / "fig_03_rfm_segments.png", dpi=170, bbox_inches="tight")
    plt.close(fig)


# --- Figure 4: forecast -----------------------------------------------------------
def fig_forecast():
    f = pd.read_csv(ROOT / "powerbi" / "fact_forecasts.csv", parse_dates=["date"])
    hist = q("""SELECT date(o.order_purchase_timestamp) d, SUM(i.price) v
                FROM order_items i JOIN orders o USING(order_id)
                WHERE o.order_status='delivered' GROUP BY 1 ORDER BY 1""")
    hist["d"] = pd.to_datetime(hist.d)
    hist = hist[(hist.d >= "2018-05-01") & (hist.d <= "2018-07-31")]
    test = pd.read_csv(ROOT / "outputs" / "tables" / "forecast_test_metrics.csv").iloc[0]

    fig, ax = plt.subplots(figsize=(13.5, 6))
    ax.fill_between(f.date, f.lower_bound, f.upper_bound, color=S2, alpha=0.13, zorder=2,
                    label="90% empirical interval", linewidth=0)
    ax.plot(hist.d, hist.v, color=S1, linewidth=1.6, zorder=3, label="Actual")
    back = f[f.period_type == "Backtest"]
    ax.plot(back.date, back.actual, color=S1, linewidth=1.6, zorder=3)
    ax.plot(f.date, f.forecast, color=S2, linewidth=2, zorder=4, label="Forecast (SARIMA)")
    ax.axvline(pd.Timestamp("2018-07-04"), color=INK_MUTED, linewidth=0.9, linestyle=(0, (3, 3)), zorder=2)
    ax.axvline(pd.Timestamp("2018-08-01"), color=INK_MUTED, linewidth=0.9, linestyle=(0, (3, 3)), zorder=2)
    top = ax.get_ylim()[1]
    for x, lab in ((pd.Timestamp("2018-06-15"), "observed"),
                   (pd.Timestamp("2018-07-17"), "backtest"),
                   (pd.Timestamp("2018-08-14"), "forecast horizon")):
        ax.text(x, top * 0.97, lab, ha="center", fontsize=9, color=INK_MUTED)
    strip(ax)
    ax.yaxis.set_major_formatter(FuncFormatter(brl))
    ax.legend(frameon=False, loc="lower left", fontsize=9.5, ncol=3)
    title(ax, "Daily delivered product sales — actual, backtest and 28-day forecast",
          f"SARIMA(1,1,1)x(1,0,1,7) selected on rolling-origin validation · "
          f"test WAPE {test.wape_pct:.1f}% · aggregate planning only, not daily commitments")
    fig.savefig(FIG / "fig_04_forecast.png", dpi=170, bbox_inches="tight")
    plt.close(fig)


# --- Figure 5: delivery drives reviews --------------------------------------------
def fig_delivery_reviews():
    d = q("""SELECT CAST(julianday(order_delivered_customer_date)
                        - julianday(order_purchase_timestamp) AS INT) days, review_score
             FROM master_orders WHERE order_status='delivered'
               AND review_score IS NOT NULL AND order_delivered_customer_date IS NOT NULL""")
    d = d[(d.days >= 0) & (d.days <= 45)]
    bins = [0, 3, 7, 10, 14, 21, 30, 46]
    labels = ["0-3", "4-7", "8-10", "11-14", "15-21", "22-30", "31-45"]
    d["bucket"] = pd.cut(d.days, bins=bins, labels=labels, right=False)
    g = d.groupby("bucket", observed=True).agg(score=("review_score", "mean"),
                                               n=("review_score", "size")).reset_index()

    fig, ax = plt.subplots(figsize=(11.5, 5.6))
    ax.bar(range(len(g)), g.score, color=S1, width=0.62, zorder=3)
    for i, (s, n) in enumerate(zip(g.score, g.n)):
        ax.text(i, s + 0.06, f"{s:.2f}", ha="center", fontsize=10, fontweight="bold", color=INK)
        ax.text(i, 0.12, f"n={n:,}", ha="center", fontsize=8.5, color=SURFACE)
    strip(ax)
    ax.set_xticks(range(len(g))); ax.set_xticklabels(g.bucket, fontsize=10)
    ax.set_ylim(0, 5); ax.set_yticks([0, 1, 2, 3, 4, 5])
    ax.set_xlabel("Days from purchase to delivery", fontsize=10, labelpad=10)
    title(ax, "Mean review score falls as delivery time rises",
          "Delivered orders with a review · association, not established causation")
    fig.savefig(FIG / "fig_05_delivery_reviews.png", dpi=170, bbox_inches="tight")
    plt.close(fig)


# --- Figure 6: opportunity matrix -------------------------------------------------
def fig_opportunity():
    o = pd.read_csv(ROOT / "outputs" / "tables" / "revenue_opportunities.csv")
    o = o[o.orders >= 30]
    colors = {"Prioritize": S1, "Develop": S2, "Monitor": S3}

    fig, ax = plt.subplots(figsize=(12, 6.8))
    # Only classes actually present get a legend entry -- an empty swatch reads as
    # "this exists but is hidden", which is worse than omitting it.
    for name in ("Prioritize", "Develop", "Monitor"):
        s = o[o.opportunity_type == name]
        if s.empty:
            continue
        ax.scatter(s.freight_burden, s.late_rate, s=s.gmv / 900, color=colors[name],
                   alpha=0.62, linewidth=1.2, edgecolor=SURFACE, zorder=3,
                   label=f"{name}  (n={len(s)})")
    # Three labels, pushed in different directions; more than that collides in the core.
    offsets = [(-24, 30), (-28, -30), (30, -22)]
    aligns = ["right", "right", "left"]
    for (_, r), off, ha in zip(o.nlargest(3, "gmv").iterrows(), offsets, aligns):
        ax.annotate(f"{r.category.replace('_',' ')} · {r.customer_state}",
                    (r.freight_burden, r.late_rate), fontsize=9, color=INK,
                    xytext=off, textcoords="offset points", ha=ha,
                    arrowprops=dict(arrowstyle="-", color=INK_MUTED, linewidth=0.8,
                                    shrinkA=0, shrinkB=4))
    strip(ax)
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:.0%}"))
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:.0%}"))
    ax.set_xlabel("Freight burden (freight as share of GMV)", fontsize=10, labelpad=10)
    ax.set_ylabel("Late delivery rate", fontsize=10, labelpad=10)
    ax.set_xlim(0.02, 0.35)
    leg = ax.legend(frameon=False, fontsize=9.5, loc="upper right", title="Opportunity class",
                    scatterpoints=1, labelspacing=1.1)
    leg.get_title().set_fontsize(9); leg.get_title().set_color(INK_2)
    for h in leg.legend_handles:
        h.set_sizes([90])
    title(ax, "Revenue opportunity matrix — category × state",
          f"{len(o):,} cells with 30+ delivered orders · bubble area = GMV · "
          "bottom-left is healthy, top-right is revenue held back by operations")
    fig.savefig(FIG / "fig_06_opportunity_matrix.png", dpi=170, bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    FIG.mkdir(parents=True, exist_ok=True)
    for fn in (fig_executive, fig_concentration, fig_segments, fig_forecast,
               fig_delivery_reviews, fig_opportunity):
        fn()
        print(f"ok  {fn.__name__}")
