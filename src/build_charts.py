#!/usr/bin/env python3
"""P46 charts (SAMPLE data, from outputs/semantic_summary.json).

1. bridge_waterfall.png  -- Report A -> governed net revenue -> Report B
2. reports_by_month.png  -- old A vs old B vs governed, by month
3. net_revenue_margin.png-- governed net revenue + margin % by month
4. definition_gap.png    -- what each definitional choice is worth

Run: python3 src/build_charts.py
"""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs"
S = json.loads((OUT / "semantic_summary.json").read_text(encoding="utf-8"))
SAMPLE = S.get("sample", True)
TAG = "SAMPLE" if SAMPLE else "client data"
import calendar as _cal
def _mlabel(ym):
    return f"{_cal.month_abbr[int(ym[5:7])]} {ym[:4]}"
PERIOD = (f"{_mlabel(S['period_pkt'][0][:7])} - "
          f"{_mlabel(S['period_pkt'][1][:7])}")
M = S["monthly"]
PKR_M = FuncFormatter(lambda v, _: f"{v/1e6:.0f}m")
plt.rcParams.update({"font.size": 9, "axes.spines.top": False,
                     "axes.spines.right": False})


def save(fig, name):
    fig.tight_layout()
    fig.savefig(OUT / name, dpi=160)
    plt.close(fig)
    print(f"wrote outputs/{name}")


def waterfall():
    steps = [b for b in S["bridge"] if b["kind"] != "subtotal"]
    labels = ["Report A\n(Sales old)", "Duplicates", "Cancelled", "Returned",
              "Pending", "Discounts", "Tax in A", "Partial\nreturns",
              "Tax charged", "Delivery", "Cash after\ncut-off",
              "Outstanding", "Held:\ncancelled", "Held:\npending",
              "Held:\nreturned", "Report B\n(Finance old)"]
    fig, ax = plt.subplots(figsize=(11, 4.6))
    prev = steps[0]["amount_pkr"]
    ax.bar(0, prev / 1e6, color="#b03a2e")
    for i, b in enumerate(steps[1:-1], start=1):
        bottom = min(prev, b["running_total_pkr"]) / 1e6
        ax.bar(i, abs(b["amount_pkr"]) / 1e6, bottom=bottom,
               color="#c0392b" if b["amount_pkr"] < 0 else "#1e8449")
        ax.plot([i - 0.4, i - 0.4], [prev / 1e6, prev / 1e6], color="#888", lw=0.8)
        prev = b["running_total_pkr"]
    ax.bar(len(steps) - 1, prev / 1e6, color="#1a5276")
    gov = S["net_revenue_pkr"] / 1e6
    ax.axhline(gov, color="#1a5276", ls="--", lw=1.2)
    ax.text(7.6, gov - 6.5,
            f"governed net revenue PKR {S['net_revenue_pkr']:,}",
            color="#1a5276", fontsize=8.5, ha="right")
    ax.set_xticks(range(len(labels)))
    ax.set_xticklabels(labels, fontsize=7.5, rotation=18, ha="right")
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:.0f}m"))
    ax.set_ylabel(f"PKR millions ({TAG})")
    ax.set_title("Why two reports disagreed: every rupee of the gap, named\n"
                 f"{S['business']}, {PERIOD}",
                 fontsize=10.5)
    save(fig, "bridge_waterfall.png")


def by_month():
    months = [m["month"][2:] for m in M]
    x = range(len(months))
    fig, ax = plt.subplots(figsize=(10, 4.4))
    ax.plot(x, [m["report_a_old_pkr"] / 1e6 for m in M], marker="o",
            color="#b03a2e", label="Report A old (Sales: gross+tax, all statuses, UTC month)")
    ax.plot(x, [m["report_b_old_pkr"] / 1e6 for m in M], marker="s",
            color="#7d6608", label="Report B old (Finance: net cash, payment month)")
    ax.plot(x, [m["net_revenue_pkr"] / 1e6 for m in M], marker="D", lw=2.4,
            color="#1a5276", label="Governed net revenue (both reports now)")
    ax.fill_between(x, [m["report_a_old_pkr"] / 1e6 for m in M],
                    [m["net_revenue_pkr"] / 1e6 for m in M],
                    color="#b03a2e", alpha=0.10)
    ax.set_xticks(list(x)); ax.set_xticklabels(months, rotation=30)
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:.0f}m"))
    ax.set_ylabel(f"PKR millions ({TAG})")
    ax.legend(fontsize=8, frameon=False, loc="upper left")
    ax.set_title("Same business, three 'revenues' -- until the definition was governed")
    save(fig, "reports_by_month.png")


def revenue_margin():
    months = [m["month"][2:] for m in M]
    x = range(len(months))
    margin_pct = [100 * m["gross_margin_pkr"] / m["net_revenue_pkr"]
                  if m["net_revenue_pkr"] else 0 for m in M]
    fig, ax = plt.subplots(figsize=(10, 4.4))
    ax.bar(x, [m["net_revenue_pkr"] / 1e6 for m in M], color="#2e86c1",
           label="Governed net revenue")
    ax2 = ax.twinx()
    ax2.plot(x, margin_pct, color="#1e8449", marker="o", lw=2,
             label="Gross margin %")
    ax2.set_ylim(min(margin_pct) - 4, max(margin_pct) + 4)
    ax2.set_ylabel("Gross margin %")
    ax.set_xticks(list(x)); ax.set_xticklabels(months, rotation=30)
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:.0f}m"))
    ax.set_ylabel(f"PKR millions ({TAG})")
    h1, l1 = ax.get_legend_handles_labels()
    h2, l2 = ax2.get_legend_handles_labels()
    ax.legend(h1 + h2, l1 + l2, fontsize=8.5, frameon=False)
    ax.set_title("Governed net revenue and gross margin % by order month (PKT)")
    save(fig, "net_revenue_margin.png")


def definition_gap():
    items = [(b["component"], abs(b["amount_pkr"]))
             for b in S["bridge"] if b["kind"] == "adjust"]
    items.sort(key=lambda t: t[1])
    fig, ax = plt.subplots(figsize=(10, 4.8))
    ax.barh([t[0] for t in items], [t[1] / 1e6 for t in items],
            color="#6c3483")
    for i, (_, v) in enumerate(items):
        ax.text(v / 1e6 + 0.25, i, f"PKR {v:,}", va="center", fontsize=8)
    ax.set_xlim(0, max(v for _, v in items) / 1e6 * 1.28)
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:.0f}m"))
    ax.set_xlabel(f"PKR millions ({TAG}) -- size of each definitional difference")
    ax.set_title("What each ungoverned choice was worth in the A-vs-B gap")
    save(fig, "definition_gap.png")


if __name__ == "__main__":
    waterfall(); by_month(); revenue_margin(); definition_gap()
