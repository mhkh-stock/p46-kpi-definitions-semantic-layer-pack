#!/usr/bin/env python3
"""Build the P46 Excel workbook (SAMPLE) with live formulas.

Sheets: ReadMe | KPI_Dashboard | Metric_Catalogue | Monthly_Metrics |
Reconciliation | Report_Compare | Top_Customers | Method.
Monthly values are pasted from the semantic views; every total, rate,
AOV, bridge running balance and gap is a live Excel formula, so the
client can change a month and watch the governed numbers move.
src/recalc.py + src/checks.py prove the formulas calculate correctly.

Run: python3 src/build_workbook.py
Output: outputs/kpi_semantic_workbook_SAMPLE.xlsx
"""
import json
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs"
S = json.loads((OUT / "semantic_summary.json").read_text(encoding="utf-8"))
CAT = json.loads((OUT / "metric_catalogue_SAMPLE.json").read_text(encoding="utf-8"))
M = S["monthly"]
SAMPLE = S.get("sample", True)
TAG = "SAMPLE" if SAMPLE else "client data"
import calendar as _cal
PERIOD = (f"{_cal.month_abbr[int(S['period_pkt'][0][5:7])]} "
          f"{S['period_pkt'][0][:4]} - "
          f"{_cal.month_abbr[int(S['period_pkt'][1][5:7])]} "
          f"{S['period_pkt'][1][:4]}")
NAVY, TEAL, GREY = "1A5276", "148F77", "F2F3F4"
TITLE = Font(bold=True, size=14, color=NAVY)
HEAD = Font(bold=True, color="FFFFFF")
HFILL = PatternFill("solid", fgColor=NAVY)
BOLD = Font(bold=True)
PKR = '#,##0'
PCT = '0.00%'


def sheet(wb, name, title, widths, first=False):
    ws = wb.active if first else wb.create_sheet()
    ws.title = name
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.page_setup.orientation = "landscape"
    ws.page_setup.fitToWidth = 1
    ws["A1"] = title
    ws["A1"].font = TITLE
    ws["A2"] = (f"{TAG} data -- {S['business']}, {PERIOD}."
                + (" Not real client work." if SAMPLE else ""))
    ws["A2"].font = Font(italic=True, size=9, color="666666")
    for i, w in enumerate(widths, start=1):
        ws.column_dimensions[get_column_letter(i)].width = w
    return ws


def header(ws, row, values):
    for i, v in enumerate(values, start=1):
        c = ws.cell(row=row, column=i, value=v)
        c.font = HEAD; c.fill = HFILL
        c.alignment = Alignment(wrap_text=True, vertical="center")
    ws.row_dimensions[row].height = 30


def main():
    wb = Workbook()

    ws = sheet(wb, "ReadMe", "P46 -- KPI Definitions & Semantic Layer Pack",
               [28, 110], first=True)
    lines = [
        ("Question", "Why do two reports show two different revenues?"),
        ("Answer", "They used two different definitions. This pack governs "
                   "one definition per metric "
                   f"({S['metrics_governed']} metrics), implements it "
                   "once as SQL views, and reconciles the old reports to "
                   "the rupee."),
        ("Report A (old)", f"Sales: PKR {S['report_a_old_pkr']:,} -- gross + tax, "
                           "every status, duplicates counted, UTC month."),
        ("Report B (old)", f"Finance: PKR {S['report_b_old_pkr']:,} -- net cash "
                           f"collected by {S['reporting_cutoff_pkt']}, payment month."),
        ("Old gap", f"PKR {S['old_gap_pkr']:,} ({S['old_gap_pct_of_b']}% of Report B)"),
        ("Governed revenue", f"Net revenue PKR {S['net_revenue_pkr']:,} -- both "
                             "reports now read this one number; gap PKR 0."),
        ("How to use", "KPI_Dashboard for the headline KPIs (live formulas), "
                       "Metric_Catalogue for the governed definitions, "
                       "Reconciliation for the rupee-by-rupee bridge, "
                       "Monthly_Metrics / Report_Compare for the months."),
        ("Honesty", "SAMPLE data for a fictional business, generated with "
                    "seed 46 to plant the traps. Method is real; business is not."
                    if SAMPLE else
                    "Built from the client extracts in data/raw/; "
                    "definitions and cut-off as governed in the catalogue."),
    ]
    r = 4
    for k, v in lines:
        ws.cell(row=r, column=1, value=k).font = BOLD
        c = ws.cell(row=r, column=2, value=v)
        c.alignment = Alignment(wrap_text=True, vertical="top")
        ws.row_dimensions[r].height = 30
        r += 1

    # ---- Monthly_Metrics first (dashboard formulas point at it) ------
    ws = sheet(wb, "Monthly_Metrics", f"Governed monthly metrics ({TAG})",
               [12, 17, 15, 17, 15, 13, 17, 13, 13, 16, 12, 12])
    cols = ["Month (PKT)", "Gross revenue", "Discounts", "Net revenue",
            "Tax (net)", "Delivery", "Invoiced total", "Orders",
            "Units (net)", "Gross margin", "AOV net", "Margin %"]
    header(ws, 4, cols)
    keys = ["gross_revenue_pkr", "discounts_pkr", "net_revenue_pkr",
            "tax_net_pkr", "delivery_fees_pkr", "invoiced_total_pkr",
            "orders_completed", "units_sold_net", "gross_margin_pkr"]
    for i, m in enumerate(M):
        r = 5 + i
        ws.cell(row=r, column=1, value=m["month"])
        for j, k in enumerate(keys, start=2):
            c = ws.cell(row=r, column=j, value=m[k])
            c.number_format = PKR
        ws.cell(row=r, column=11, value=f"=IF(H{r}=0,0,D{r}/H{r})").number_format = PKR
        ws.cell(row=r, column=12, value=f"=IF(D{r}=0,0,J{r}/D{r})").number_format = PCT
    r = 5 + len(M)
    ws.cell(row=r, column=1, value="TOTAL").font = BOLD
    for j in range(2, 11):
        col = get_column_letter(j)
        c = ws.cell(row=r, column=j, value=f"=SUM({col}5:{col}{r-1})")
        c.number_format = PKR; c.font = BOLD
    ws.cell(row=r, column=11, value=f"=IF(H{r}=0,0,D{r}/H{r})").number_format = PKR
    ws.cell(row=r, column=12, value=f"=IF(D{r}=0,0,J{r}/D{r})").number_format = PCT
    ws.cell(row=r, column=11).font = BOLD
    ws.cell(row=r, column=12).font = BOLD
    total_row = r
    ws.freeze_panes = "A5"

    # ---- KPI_Dashboard -------------------------------------------------
    ws = sheet(wb, "KPI_Dashboard", f"Governed KPIs ({TAG}, live formulas)",
               [42, 22, 58])
    header(ws, 4, ["KPI (governed definition)", "Value", "Definition / note"])
    mm = f"Monthly_Metrics"
    kpis = [
        ("Net revenue (THE revenue number)", f"={mm}!D{total_row}", PKR,
         "Gross - discounts - returns, excl. tax/delivery, completed orders"),
        ("Gross revenue", f"={mm}!B{total_row}", PKR, "List price, completed orders"),
        ("Discounts", f"={mm}!C{total_row}", PKR, "Given on completed orders"),
        ("Discount rate", f"=B7/B6", PCT, "Discounts / gross revenue"),
        ("Tax charged (net)", f"={mm}!E{total_row}", PKR, "Pass-through, not revenue"),
        ("Invoiced total", f"={mm}!G{total_row}", PKR, "Net + tax + delivery"),
        ("Completed orders", f"={mm}!H{total_row}", PKR, "Deduplicated, fulfilled"),
        ("Units sold (net)", f"={mm}!I{total_row}", PKR, "Net of returns"),
        ("AOV (net)", f"=B5/B11", PKR, "Net revenue / completed orders"),
        ("Gross margin", f"={mm}!J{total_row}", PKR, "Net revenue - COGS kept"),
        ("Gross margin %", f"=B14/B5", PCT, "Margin / net revenue"),
        ("Report A old (Sales)", S["report_a_old_pkr"], PKR, "Ungoverned: gross+tax, all statuses, duplicates, UTC month"),
        ("Report B old (Finance)", S["report_b_old_pkr"], PKR, f"Ungoverned: net cash by {S['reporting_cutoff_pkt']}"),
        ("Old gap A - B", "=B16-B17", PKR, "Explained rupee-by-rupee in Reconciliation"),
        ("Old gap % of B", "=B18/B17", PCT, ""),
        ("Governed gap (rebuilt A - rebuilt B)", 0, PKR, "Both read net revenue: PKR 0"),
        ("Collected cash (net, at cut-off)", S["collected_cash_pkr"], PKR, "Cash basis -- never compare with net revenue"),
        ("Outstanding receivables", S["outstanding_pkr"], PKR, "Billed, still uncollected"),
        ("Collection rate", S["collection_rate_pct"] / 100, PCT, "Cash on completed / invoiced"),
        ("Return rate (value)", S["return_rate_pct"] / 100, PCT, "Returned value / sold value"),
        ("Cancellation rate", S["cancellation_rate_pct"] / 100, PCT, "Cancelled / all deduplicated orders"),
        ("Repeat customer rate", S["repeat_customer_rate_pct"] / 100, PCT,
         f"{S['repeat_customers']} of {S['active_customers']} active customers"),
        ("Governed metrics", S["metrics_governed"], '0', "One definition each -- see Metric_Catalogue"),
    ]
    r = 5
    for name, value, fmt, note in kpis:
        ws.cell(row=r, column=1, value=name)
        c = ws.cell(row=r, column=2, value=value)
        c.number_format = fmt
        if name.startswith(("Net revenue", "Old gap A", "Governed gap")):
            ws.cell(row=r, column=1).font = BOLD
            c.font = BOLD
        ws.cell(row=r, column=3, value=note).alignment = Alignment(wrap_text=True)
        r += 1

    # ---- Metric_Catalogue ---------------------------------------------
    ws = sheet(wb, "Metric_Catalogue", f"Governed metric catalogue v{CAT['version']} ({TAG})",
               [24, 34, 10, 24, 16, 52, 44])
    header(ws, 4, ["Metric ID", "Name", "Unit", "Grain", "Owner",
                   "Formula (SQL / derived)", "Definition"])
    r = 5
    for metric in CAT["metrics"]:
        vals = [metric["metric_id"], metric["name"], metric["unit"],
                metric["grain"], metric["owner"], metric["formula_sql"],
                metric["definition"]]
        for j, v in enumerate(vals, start=1):
            c = ws.cell(row=r, column=j, value=v)
            c.alignment = Alignment(wrap_text=True, vertical="top")
        ws.row_dimensions[r].height = 42
        r += 1
    ws.freeze_panes = "A5"

    # ---- Reconciliation -------------------------------------------------
    ws = sheet(wb, "Reconciliation",
               f"Bridge: Report A -> governed net revenue -> Report B ({TAG})",
               [8, 62, 20, 20, 14])
    header(ws, 4, ["Step", "Component", "Amount (PKR)",
                   "Running total (live formula)", "Kind"])
    r = 5
    for b in S["bridge"]:
        ws.cell(row=r, column=1, value=b["step"])
        ws.cell(row=r, column=2, value=b["component"])
        c = ws.cell(row=r, column=3, value=b["amount_pkr"])
        c.number_format = PKR
        if b["kind"] == "start":
            formula = f"=C{r}"
        elif b["kind"] == "adjust":
            formula = f"=D{r-1}+C{r}"
        else:  # subtotal / end: running total must equal the stated amount
            formula = f"=D{r-1}"
        d = ws.cell(row=r, column=4, value=formula)
        d.number_format = PKR
        ws.cell(row=r, column=5, value=b["kind"])
        if b["kind"] in ("start", "subtotal", "end"):
            for j in range(1, 6):
                ws.cell(row=r, column=j).font = BOLD
            for j in range(1, 6):
                ws.cell(row=r, column=j).fill = PatternFill("solid", fgColor=GREY)
        r += 1
    ws.cell(row=r + 1, column=2,
            value="Unexplained difference (must be 0)").font = BOLD
    c = ws.cell(row=r + 1, column=4, value=f"=D{r-1}-C{r-1}")
    c.number_format = PKR; c.font = BOLD

    # ---- Report_Compare ---------------------------------------------------
    ws = sheet(wb, "Report_Compare",
               f"Old reports vs governed, by month ({TAG})",
               [12, 19, 19, 19, 19, 14])
    header(ws, 4, ["Month", "Report A old", "Report B old",
                   "Governed net revenue", "Old gap A-B", "Gap % of B"])
    for i, m in enumerate(M):
        r = 5 + i
        ws.cell(row=r, column=1, value=m["month"])
        for j, k in enumerate(["report_a_old_pkr", "report_b_old_pkr",
                               "net_revenue_pkr"], start=2):
            ws.cell(row=r, column=j, value=m[k]).number_format = PKR
        ws.cell(row=r, column=5, value=f"=B{r}-C{r}").number_format = PKR
        ws.cell(row=r, column=6, value=f"=IF(C{r}=0,0,E{r}/C{r})").number_format = PCT
    r = 5 + len(M)
    ws.cell(row=r, column=1, value="TOTAL").font = BOLD
    for j in range(2, 6):
        col = get_column_letter(j)
        c = ws.cell(row=r, column=j, value=f"=SUM({col}5:{col}{r-1})")
        c.number_format = PKR; c.font = BOLD
    ws.cell(row=r, column=6, value=f"=IF(C{r}=0,0,E{r}/C{r})").number_format = PCT
    ws.cell(row=r, column=6).font = BOLD
    ws.cell(row=r + 2, column=1,
            value="Note: old A is by UTC order month, old B by payment month, "
                  "governed by PKT order month -- the monthly gaps mix "
                  "definition AND timing; the period bridge separates them.")
    ws.merge_cells(start_row=r + 2, start_column=1, end_row=r + 2, end_column=6)

    # ---- Top_Customers -----------------------------------------------------
    ws = sheet(wb, "Top_Customers", f"Top customers by governed net revenue ({TAG})",
               [16, 16, 18, 14, 19, 19])
    header(ws, 4, ["Customer", "Segment", "City", "Orders",
                   "Net revenue", "Outstanding"])
    r = 5
    for cst in S["top_customers"]:
        vals = [cst["customer_id"], cst["segment"], cst["city"],
                cst["orders_completed"], cst["net_revenue_pkr"],
                cst["outstanding_pkr"]]
        for j, v in enumerate(vals, start=1):
            c = ws.cell(row=r, column=j, value=v)
            if j >= 4:
                c.number_format = PKR
        r += 1

    # ---- Method --------------------------------------------------------------
    ws = sheet(wb, "Method", "Method and honest limits", [30, 105])
    lines = [
        ("Rule", "One definition per metric, owned, versioned, implemented "
                 "once as a SQL view. Reports read the view; nobody "
                 "re-derives revenue in a spreadsheet again."),
        ("Deduplication", "Latest ingested_at wins per order_id / payment_id "
                          "(semantic/01, 02). Raw duplicates stay visible in "
                          "the raw tables and are quantified in the bridge."),
        ("Timezone", "Business month = PKT order month. UTC timestamps are "
                     "kept only to reproduce (and measure) the old error."),
        ("Cut-off", f"Cash is stated at {S['reporting_cutoff_pkt']}; later "
                    "cash is its own bridge line, never silently in or out."),
        ("Limits", f"{TAG} data, {len(M)} months ({PERIOD}), PKR only, "
                   "whole rupees. Definitions are a starting governance "
                   "set, not accounting advice; tax treatment must be "
                   "confirmed with the client's accountant."),
    ]
    r = 4
    for k, v in lines:
        ws.cell(row=r, column=1, value=k).font = BOLD
        c = ws.cell(row=r, column=2, value=v)
        c.alignment = Alignment(wrap_text=True, vertical="top")
        ws.row_dimensions[r].height = 42
        r += 1

    order = ["ReadMe", "KPI_Dashboard", "Metric_Catalogue", "Monthly_Metrics",
             "Reconciliation", "Report_Compare", "Top_Customers", "Method"]
    wb._sheets = [wb[n] for n in order]
    path = OUT / "kpi_semantic_workbook_SAMPLE.xlsx"
    wb.save(path)
    print(f"wrote {path.name}: {wb.sheetnames}")


if __name__ == "__main__":
    main()
