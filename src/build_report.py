#!/usr/bin/env python3
"""Build the P46 PDF report (SAMPLE) with reportlab.

Run: python3 src/build_report.py   (after analysis + charts)
Output: outputs/kpi_semantic_report_SAMPLE.pdf
"""
import json
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (Image, PageBreak, Paragraph, SimpleDocTemplate,
                                Spacer, Table, TableStyle)

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs"
S = json.loads((OUT / "semantic_summary.json").read_text(encoding="utf-8"))
CAT = json.loads((OUT / "metric_catalogue_SAMPLE.json").read_text(encoding="utf-8"))
SAMPLE = S.get("sample", True)
TAG = "SAMPLE" if SAMPLE else "client data"
import calendar as _cal
PERIOD = (f"{_cal.month_abbr[int(S['period_pkt'][0][5:7])]} "
          f"{S['period_pkt'][0][:4]} - "
          f"{_cal.month_abbr[int(S['period_pkt'][1][5:7])]} "
          f"{S['period_pkt'][1][:4]}")
NAVY = colors.HexColor("#1A5276")
styles = getSampleStyleSheet()
H1 = ParagraphStyle("H1x", parent=styles["Heading1"], textColor=NAVY, fontSize=17)
H2 = ParagraphStyle("H2x", parent=styles["Heading2"], textColor=NAVY, fontSize=13)
BODY = ParagraphStyle("Bodyx", parent=styles["BodyText"], fontSize=10, leading=14.5)
SMALL = ParagraphStyle("Smallx", parent=BODY, fontSize=8.5, leading=11.5)


def pkr(v):
    return f"PKR {v:,}"


def table(data, widths, header=True, fontsize=8.5):
    t = Table(data, colWidths=widths, repeatRows=1 if header else 0)
    style = [("FONTNAME", (0, 0), (-1, -1), "Helvetica"),
             ("FONTSIZE", (0, 0), (-1, -1), fontsize),
             ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#BDC3C7")),
             ("VALIGN", (0, 0), (-1, -1), "TOP"),
             ("TOPPADDING", (0, 0), (-1, -1), 3),
             ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]
    if header:
        style += [("BACKGROUND", (0, 0), (-1, 0), NAVY),
                  ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                  ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold")]
    t.setStyle(TableStyle(style))
    return t


def footer(canvas, doc):
    canvas.saveState()
    canvas.setFont("Helvetica-Oblique", 8)
    canvas.setFillColor(colors.HexColor("#666666"))
    canvas.drawString(15 * mm, 12 * mm,
                      "SAMPLE -- Neelum General Wholesale is fictional; "
                      "all data is synthetic demo data." if SAMPLE else
                      f"Client data -- {S['business']}, {PERIOD}.")
    canvas.drawRightString(195 * mm, 12 * mm, f"Page {doc.page}")
    canvas.restoreState()


def main():
    doc = SimpleDocTemplate(str(OUT / "kpi_semantic_report_SAMPLE.pdf"),
                            pagesize=A4, leftMargin=15 * mm, rightMargin=15 * mm,
                            topMargin=16 * mm, bottomMargin=16 * mm,
                            title=f"P46 KPI Definitions & Semantic Layer ({TAG})",
                            author="Hashir (SAMPLE delivery)" if SAMPLE else "Hashir")
    e = []
    e.append(Paragraph("Why do two reports show two different revenues?", H1))
    e.append(Paragraph(
        f"P46 -- KPI Definitions &amp; Semantic Layer Pack ({TAG} delivery). "
        + ("Neelum General Wholesale, Muzaffarabad is a <b>fictional</b> "
           "business; " if SAMPLE else f"{S['business']}; ")
        + f"the {S['orders_deduped']:,} orders over {PERIOD} "
        + ("are synthetic demo data generated with planted definitional "
           "traps. This is never claimed as real client work; it proves "
           "the method." if SAMPLE else
           "are the client extracts as landed, deduplicated under the "
           "governed rules."), BODY))
    e.append(Spacer(1, 4 * mm))
    e.append(table([
        ["Report", "Old definition", "Old number"],
        ["A -- Sales", "Gross list price + tax, every status (cancelled, "
         "pending, returned included), duplicate rows counted, month by UTC",
         pkr(S["report_a_old_pkr"])],
        ["B -- Finance", "Net cash collected (payments - refunds) by "
         f"{S['reporting_cutoff_pkt']}, month by payment date",
         pkr(S["report_b_old_pkr"])],
        ["Gap", f"{S['old_gap_pct_of_b']}% of Report B -- neither team made an "
         "arithmetic error; they answered different questions", pkr(S["old_gap_pkr"])],
        ["Governed", "Net revenue: gross - discounts - returns, excl. tax and "
         "delivery, completed orders, PKT order month. Both reports rebuilt "
         "on it agree exactly", pkr(S["net_revenue_pkr"])],
    ], [28 * mm, 102 * mm, 42 * mm]))
    e.append(Spacer(1, 3 * mm))
    e.append(Paragraph(
        f"The governed catalogue defines <b>{S['metrics_governed']} metrics</b>, "
        "each with formula, grain, filters, owner and version, implemented "
        "once as SQL views (semantic/*.sql). Gross revenue "
        f"{pkr(S['gross_revenue_pkr'])}, discounts {pkr(S['discounts_pkr'])} "
        f"({S['discount_rate_pct']}%), gross margin {pkr(S['gross_margin_pkr'])} "
        f"({S['margin_pct']}%), AOV {pkr(round(S['aov_net_pkr']))} over "
        f"{S['orders_completed']:,} completed orders and "
        f"{S['units_sold_net']:,} units. Collection rate "
        f"{S['collection_rate_pct']}% with {pkr(S['outstanding_pkr'])} still "
        "outstanding -- a cash fact, reported separately from revenue, "
        "never mixed into it.", BODY))
    e.append(Spacer(1, 3 * mm))
    e.append(Image(str(OUT / "bridge_waterfall.png"), width=180 * mm, height=75 * mm))
    e.append(PageBreak())

    e.append(Paragraph("The reconciliation: every rupee named", H2))
    e.append(Paragraph(
        "The bridge starts at Report A, removes each definitional "
        "difference in turn, passes through governed net revenue, then "
        "adds back the cash-basis items to land exactly on Report B. "
        f"Unexplained difference: <b>{pkr(S['bridge_unexplained_pkr'])}</b>. "
        "There is no 'other / rounding' line.", BODY))
    e.append(Spacer(1, 3 * mm))
    data = [["Step", "Component", "Amount (PKR)", "Running total"]]
    for b in S["bridge"]:
        data.append([str(b["step"]), b["component"], f"{b['amount_pkr']:,}",
                     f"{b['running_total_pkr']:,}"])
    e.append(table(data, [14 * mm, 92 * mm, 33 * mm, 33 * mm]))
    e.append(Spacer(1, 3 * mm))
    e.append(Paragraph(
        "The biggest single cause is tax: Sales reported tax-inclusive "
        "totals as revenue. Next come discounts never deducted, "
        "outstanding receivables Finance had not collected, and "
        "cancelled/pending/returned orders Sales counted as sales. "
        f"Duplicates alone added {pkr(S['duplicate_order_value_pkr'])} to "
        f"Report A, and {S['month_boundary_orders']} orders placed just "
        "after midnight PKT on the 1st fell into the previous month in "
        "the UTC-based report -- small, but exactly the kind of "
        "month-end argument a governed timezone ends.", BODY))
    e.append(Spacer(1, 3 * mm))
    e.append(Image(str(OUT / "definition_gap.png"), width=175 * mm, height=84 * mm))
    e.append(PageBreak())

    e.append(Paragraph("The governed metric catalogue", H2))
    e.append(Paragraph(
        "One definition per metric. Each metric has an owner who "
        "approves changes, a version, and a formula implemented in the "
        "semantic views -- the catalogue is exported from the same JSON "
        "the build reads, so documentation cannot drift from code.", BODY))
    e.append(Spacer(1, 3 * mm))
    data = [["Metric", "Unit", "Grain", "Owner", "Definition (short)"]]
    for m in CAT["metrics"]:
        data.append([m["name"], m["unit"], m["grain"], m["owner"],
                     m["definition"][:110] + ("..." if len(m["definition"]) > 110 else "")])
    e.append(table(data, [42 * mm, 16 * mm, 34 * mm, 26 * mm, 54 * mm], fontsize=7.8))
    e.append(PageBreak())

    e.append(Paragraph("Months, honestly compared", H2))
    e.append(Image(str(OUT / "reports_by_month.png"), width=180 * mm, height=79 * mm))
    e.append(Spacer(1, 3 * mm))
    e.append(Image(str(OUT / "net_revenue_margin.png"), width=180 * mm, height=79 * mm))
    e.append(Spacer(1, 3 * mm))
    data = [["Month", "Report A old", "Report B old", "Governed net",
             "Orders", "Margin %"]]
    for m in S["monthly"]:
        data.append([m["month"], f"{m['report_a_old_pkr']:,}",
                     f"{m['report_b_old_pkr']:,}", f"{m['net_revenue_pkr']:,}",
                     f"{m['orders_completed']:,}",
                     f"{100*m['gross_margin_pkr']/m['net_revenue_pkr']:.1f}%"
                     if m['net_revenue_pkr'] else "n/a"])
    data.append(["TOTAL", f"{S['report_a_old_pkr']:,}", f"{S['report_b_old_pkr']:,}",
                 f"{S['net_revenue_pkr']:,}", f"{S['orders_completed']:,}",
                 f"{S['margin_pct']}%"])
    e.append(table(data, [24 * mm, 36 * mm, 36 * mm, 36 * mm, 22 * mm, 22 * mm]))
    e.append(Spacer(1, 3 * mm))
    e.append(Paragraph(
        "Monthly old-report gaps mix definition <i>and</i> timing (UTC vs "
        "PKT month, order month vs payment month), which is why the "
        "period bridge -- not any single month -- is the proof. "
        "Category mix (governed net revenue): " +
        "; ".join(f"{c['category']} {pkr(c['net_revenue_pkr'])}"
                  for c in S["category_net_revenue"]) + ".", BODY))
    e.append(PageBreak())

    e.append(Paragraph("Method, governance and honest limits", H2))
    bullets = [
        "<b>Define once.</b> semantic/01-02 deduplicate (latest ingested_at "
        "wins per business key); 03-04 define line and order money once; "
        "05-09 expose monthly, old-report, bridge, customer and product "
        "views. Every report reads a view.",
        "<b>Own every metric.</b> The catalogue names an owner and version "
        "per metric; a definition change is a version bump with the "
        "bridge re-run, not a quiet spreadsheet edit.",
        "<b>Separate accrual from cash.</b> Net revenue (accrual) and "
        "collected revenue (cash) are both governed, both reported, and "
        "never compared as if they were the same number.",
        "<b>State the cut-off and timezone.</b> PKT order month; cash at "
        f"{S['reporting_cutoff_pkt']} with later cash as its own named line.",
        "<b>Verify independently.</b> src/checks.py recomputes every "
        "headline from the raw CSVs without SQL, re-derives the bridge, "
        "and recalculates the workbook formulas in LibreOffice.",
        f"<b>Limits.</b> {TAG} data, {len(S['monthly'])} months ({PERIOD}), "
        "PKR only, whole rupees. This is a governance starting set, not "
        "accounting or tax advice -- the client's accountant confirms "
        "tax treatment. Real client data with messier keys (no stable "
        "order_id, no ingested_at) needs the deduplication rule agreed "
        "before building, which the package note states plainly.",
    ]
    for b in bullets:
        e.append(Paragraph(b, BODY, bulletText="•"))
        e.append(Spacer(1, 1.5 * mm))
    e.append(Paragraph(
        "Deliverables: this report, the live-formula workbook "
        "(KPI_Dashboard, Metric_Catalogue, Monthly_Metrics, "
        "Reconciliation, Report_Compare, Top_Customers), the semantic "
        "SQL views, the metric catalogue (CSV/JSON), the reconciliation "
        "and monthly CSVs, and a one-command rebuild "
        "(python3 src/run_all.py).", BODY))
    doc.build(e, onFirstPage=footer, onLaterPages=footer)
    print("wrote outputs/kpi_semantic_report_SAMPLE.pdf")


if __name__ == "__main__":
    main()
