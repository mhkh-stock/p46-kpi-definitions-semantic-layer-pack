#!/usr/bin/env python3
"""P46 verification suite: independent recomputation, no SQL trust.

Every headline is recomputed from the raw CSVs with plain Python
(deduplication, order money, old reports, bridge, monthly metrics),
then compared against: the SQLite semantic views, the summary JSON,
the exported CSVs, the metric catalogue, the LibreOffice-recalculated
workbook formulas, the PDF, and the numbers printed in README.md.
A check that cannot run (e.g. no recalc copy) fails loudly.

Run: python3 src/checks.py [--client]
"""
import csv
import json
import re
import sqlite3
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW, OUT = ROOT / "data" / "raw", ROOT / "outputs"
CLIENT = "--client" in sys.argv
CUTOFF = "2026-11-30 23:59:59"
passed = failed = 0
failures = []


def check(name, cond, detail=""):
    global passed, failed
    if cond:
        passed += 1
    else:
        failed += 1
        failures.append(f"{name} {detail}".strip())
        print(f"FAIL: {name} {detail}")


def eq(name, got, want, tol=0):
    if isinstance(got, (int, float)) and isinstance(want, (int, float)):
        ok = abs(got - want) <= tol
    else:
        ok = got == want
    check(name, ok, f"got {got!r} want {want!r}")


def load(name):
    with open(RAW / name, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def dedupe(rows, key):
    best = {}
    for row in rows:
        if key not in best or row["ingested_at"] > best[row[key]]["ingested_at"]:
            best[row[key]] = row
    return best


def main():
    S = json.loads((OUT / "semantic_summary.json").read_text(encoding="utf-8"))
    catalogue = json.loads((ROOT / "semantic" / "metric_catalogue.json")
                           .read_text(encoding="utf-8"))
    customers, products = load("customers_SAMPLE.csv"), load("products_SAMPLE.csv")
    orders_raw, items = load("orders_SAMPLE.csv"), load("order_items_SAMPLE.csv")
    returns, payments_raw = load("returns_SAMPLE.csv"), load("payments_SAMPLE.csv")
    prod = {p["product_id"]: p for p in products}
    orders = dedupe(orders_raw, "order_id")
    payments = dedupe(payments_raw, "payment_id")

    # ---- raw integrity -------------------------------------------------
    check("statuses valid", {o["status"] for o in orders.values()}
          <= {"completed", "cancelled", "pending", "returned"})
    check("every item order exists", all(i["order_id"] in orders for i in items))
    check("every payment order exists",
          all(p["order_id"] in orders for p in payments.values()))
    check("every return item exists",
          all(r["item_id"] in {i["item_id"] for i in items} for r in returns))
    bad_tax = sum(1 for i in items
                  if int(i["tax_pkr"]) != round(
                      (int(i["qty"]) * int(i["unit_price_pkr"])
                       - int(i["discount_pkr"]))
                      * float(prod[i["product_id"]]["tax_rate"])))
    eq("line tax = rate x (gross-discount) for all lines", bad_tax, 0)
    check("discounts never exceed gross",
          all(int(i["discount_pkr"]) <= int(i["qty"]) * int(i["unit_price_pkr"])
              for i in items))
    check("SAMPLE labels in customer names",
          all("(SAMPLE)" in c["customer_name"] for c in customers))

    # ---- independent order money ----------------------------------------
    ret_by_item = defaultdict(lambda: [0, 0, 0])
    for r in returns:
        a = ret_by_item[r["item_id"]]
        a[0] += int(r["returned_qty"]); a[1] += int(r["refund_excl_tax_pkr"])
        a[2] += int(r["refund_tax_pkr"])
    money = {}
    for oid, o in orders.items():
        money[oid] = {"status": o["status"], "customer_id": o["customer_id"],
                      "month": o["ordered_at_pkt"][:7],
                      "month_utc": o["ordered_at_utc"][:7],
                      "delivery": int(o["delivery_fee_pkr"]),
                      "gross": 0, "discount": 0, "tax": 0, "ret_excl": 0,
                      "ret_tax": 0, "qty": 0, "ret_qty": 0, "cogs": 0,
                      "cash_cut": 0, "cash_after": 0, "refunds_cut": 0}
    for i in items:
        m = money[i["order_id"]]
        rq, rex, rtax = ret_by_item[i["item_id"]]
        m["gross"] += int(i["qty"]) * int(i["unit_price_pkr"])
        m["discount"] += int(i["discount_pkr"]); m["tax"] += int(i["tax_pkr"])
        m["ret_excl"] += rex; m["ret_tax"] += rtax
        m["qty"] += int(i["qty"]); m["ret_qty"] += rq
        m["cogs"] += (int(i["qty"]) - rq) * int(prod[i["product_id"]]["cost_pkr"])
    for p in payments.values():
        m = money[p["order_id"]]
        signed = -int(p["amount_pkr"]) if p["kind"] == "refund" else int(p["amount_pkr"])
        if p["paid_at_pkt"] <= CUTOFF:
            m["cash_cut"] += signed
            if p["kind"] == "refund":
                m["refunds_cut"] += int(p["amount_pkr"])
        else:
            m["cash_after"] += signed
    for m in money.values():
        m["net"] = m["gross"] - m["discount"] - m["ret_excl"]
        m["tax_net"] = m["tax"] - m["ret_tax"]
        m["invoiced"] = m["net"] + m["tax_net"] + m["delivery"]

    def total(statuses, field):
        return sum(m[field] for m in money.values() if m["status"] in statuses)

    comp = ("completed",)
    # ---- summary vs independent recompute --------------------------------
    eq("summary orders_raw", S["orders_raw_rows"], len(orders_raw))
    eq("summary orders_deduped", S["orders_deduped"], len(orders))
    eq("summary payments_raw", S["payments_raw_rows"], len(payments_raw))
    eq("summary payments_deduped", S["payments_deduped"], len(payments))
    eq("summary order_lines", S["order_lines"], len(items))
    for status in ("completed", "cancelled", "pending", "returned"):
        eq(f"summary status {status}", S["status_counts"][status],
           sum(1 for m in money.values() if m["status"] == status))
    eq("gross revenue", S["gross_revenue_pkr"], total(comp, "gross"))
    eq("discounts", S["discounts_pkr"], total(comp, "discount"))
    eq("net revenue", S["net_revenue_pkr"], total(comp, "net"))
    eq("tax net", S["tax_net_pkr"], total(comp, "tax_net"))
    eq("delivery", S["delivery_fees_pkr"], total(comp, "delivery"))
    eq("invoiced", S["invoiced_total_pkr"], total(comp, "invoiced"))
    eq("units net", S["units_sold_net"],
       total(comp, "qty") - total(comp, "ret_qty"))
    eq("margin", S["gross_margin_pkr"], total(comp, "net") - total(comp, "cogs"))
    eq("cash completed cutoff", S["cash_completed_cutoff_pkr"],
       total(comp, "cash_cut"))
    eq("cash after cutoff", S["cash_after_cutoff_pkr"],
       sum(m["cash_after"] for m in money.values()))
    eq("outstanding", S["outstanding_pkr"],
       total(comp, "invoiced") - total(comp, "cash_cut") - total(comp, "cash_after"))
    eq("refunds cutoff", S["refunds_at_cutoff_pkr"],
       sum(m["refunds_cut"] for m in money.values()))
    eq("returned value", S["returned_value_pkr"],
       total(("completed", "returned"), "ret_excl"))
    eq("discount rate", S["discount_rate_pct"],
       round(100 * total(comp, "discount") / total(comp, "gross"), 2), 0.001)
    eq("margin pct", S["margin_pct"],
       round(100 * S["gross_margin_pkr"] / S["net_revenue_pkr"], 2), 0.001)
    eq("aov", S["aov_net_pkr"],
       round(S["net_revenue_pkr"] / S["orders_completed"], 2), 0.001)
    eq("collection rate", S["collection_rate_pct"],
       round(100 * total(comp, "cash_cut") / total(comp, "invoiced"), 2), 0.001)
    sold = total(("completed", "returned"), "gross") - total(
        ("completed", "returned"), "discount")
    eq("return rate", S["return_rate_pct"],
       round(100 * S["returned_value_pkr"] / sold, 2), 0.001)
    eq("cancellation rate", S["cancellation_rate_pct"],
       round(100 * S["status_counts"]["cancelled"] / len(orders), 2), 0.001)
    cust_orders = defaultdict(int)
    for m in money.values():
        if m["status"] == "completed":
            cust_orders[m["customer_id"]] += 1
    eq("active customers", S["active_customers"], len(cust_orders))
    eq("repeat customers", S["repeat_customers"],
       sum(1 for n in cust_orders.values() if n >= 2))
    eq("repeat rate", S["repeat_customer_rate_pct"],
       round(100 * S["repeat_customers"] / S["active_customers"], 2), 0.001)
    boundary = [m for m in money.values() if m["month"] != m["month_utc"]]
    eq("month-boundary orders", S["month_boundary_orders"], len(boundary))
    eq("month-boundary value", S["month_boundary_value_pkr"],
       sum(m["gross"] + m["tax"] for m in boundary))
    raw_cash = sum(-int(p["amount_pkr"]) if p["kind"] == "refund"
                   else int(p["amount_pkr"]) for p in payments_raw)
    dedup_cash = sum(-int(p["amount_pkr"]) if p["kind"] == "refund"
                     else int(p["amount_pkr"]) for p in payments.values())
    eq("duplicate payment value", S["duplicate_payment_value_pkr"],
       raw_cash - dedup_cash)

    # ---- old reports + bridge, independently ------------------------------
    items_by_order = defaultdict(list)
    for i in items:
        items_by_order[i["order_id"]].append(i)
    report_a = sum(int(i["qty"]) * int(i["unit_price_pkr"]) + int(i["tax_pkr"])
                   for o in orders_raw for i in items_by_order[o["order_id"]])
    report_b = sum(-int(p["amount_pkr"]) if p["kind"] == "refund"
                   else int(p["amount_pkr"])
                   for p in payments.values() if p["paid_at_pkt"] <= CUTOFF)
    eq("report A old", S["report_a_old_pkr"], report_a)
    eq("report B old", S["report_b_old_pkr"], report_b)
    eq("old gap", S["old_gap_pkr"], report_a - report_b)
    eq("governed gap is zero", S["governed_gap_pkr"], 0)
    dedup_all_gt = sum(m["gross"] + m["tax"] for m in money.values())
    expected_bridge = {
        1: report_a,
        2: -(report_a - dedup_all_gt),
        3: -sum(m["gross"] + m["tax"] for m in money.values()
                if m["status"] == "cancelled"),
        4: -sum(m["gross"] + m["tax"] for m in money.values()
                if m["status"] == "returned"),
        5: -sum(m["gross"] + m["tax"] for m in money.values()
                if m["status"] == "pending"),
        6: -total(comp, "discount"), 7: -total(comp, "tax"),
        8: -total(comp, "ret_excl"), 9: total(comp, "net"),
        10: total(comp, "tax_net"), 11: total(comp, "delivery"),
        12: -total(comp, "cash_after"),
        13: -(total(comp, "invoiced") - total(comp, "cash_cut")
              - total(comp, "cash_after")),
        14: total(("cancelled",), "cash_cut"),
        15: total(("pending",), "cash_cut"),
        16: total(("returned",), "cash_cut"),
        17: report_b,
    }
    running = 0
    for b in S["bridge"]:
        eq(f"bridge step {b['step']} amount", b["amount_pkr"],
           expected_bridge[b["step"]])
        if b["kind"] == "start":
            running = b["amount_pkr"]
        elif b["kind"] == "adjust":
            running += b["amount_pkr"]
        eq(f"bridge step {b['step']} running", b["running_total_pkr"], running)
        if b["kind"] in ("subtotal", "end"):
            eq(f"bridge step {b['step']} ties to running",
               b["amount_pkr"], running)
    eq("bridge unexplained", S["bridge_unexplained_pkr"], 0)
    eq("duplicate order value", S["duplicate_order_value_pkr"],
       report_a - dedup_all_gt)

    # ---- monthly, independently -------------------------------------------
    months = sorted({m["month"] for m in money.values()})
    eq("12 months", len(months), 12)
    old_a_month = defaultdict(int)
    for o in orders_raw:
        old_a_month[o["ordered_at_utc"][:7]] += sum(
            int(i["qty"]) * int(i["unit_price_pkr"]) + int(i["tax_pkr"])
            for i in items_by_order[o["order_id"]])
    old_b_month = defaultdict(int)
    for p in payments.values():
        if p["paid_at_pkt"] <= CUTOFF:
            old_b_month[p["paid_at_pkt"][:7]] += (
                -int(p["amount_pkr"]) if p["kind"] == "refund"
                else int(p["amount_pkr"]))
    for row in S["monthly"]:
        mo = row["month"]
        mm = [m for m in money.values() if m["month"] == mo]
        mc = [m for m in mm if m["status"] == "completed"]
        eq(f"{mo} gross", row["gross_revenue_pkr"], sum(m["gross"] for m in mc))
        eq(f"{mo} discounts", row["discounts_pkr"], sum(m["discount"] for m in mc))
        eq(f"{mo} net", row["net_revenue_pkr"], sum(m["net"] for m in mc))
        eq(f"{mo} tax", row["tax_net_pkr"], sum(m["tax_net"] for m in mc))
        eq(f"{mo} delivery", row["delivery_fees_pkr"], sum(m["delivery"] for m in mc))
        eq(f"{mo} invoiced", row["invoiced_total_pkr"], sum(m["invoiced"] for m in mc))
        eq(f"{mo} orders", row["orders_completed"], len(mc))
        eq(f"{mo} units", row["units_sold_net"],
           sum(m["qty"] - m["ret_qty"] for m in mc))
        eq(f"{mo} margin", row["gross_margin_pkr"],
           sum(m["net"] - m["cogs"] for m in mc))
        eq(f"{mo} returned value", row["returned_value_pkr"],
           sum(m["ret_excl"] for m in mm if m["status"] in ("completed", "returned")))
        eq(f"{mo} cancelled", row["orders_cancelled"],
           sum(1 for m in mm if m["status"] == "cancelled"))
        eq(f"{mo} orders total", row["orders_total"], len(mm))
        eq(f"{mo} collected cash", row["collected_cash_pkr"], old_b_month[mo])
        eq(f"{mo} report A old", row["report_a_old_pkr"], old_a_month[mo])
        eq(f"{mo} report B old", row["report_b_old_pkr"], old_b_month[mo])

    # ---- DB views vs independent -------------------------------------------
    con = sqlite3.connect(ROOT / "data" / "processed" / "semantic.db")
    views = [r[0] for r in con.execute(
        "SELECT name FROM sqlite_master WHERE type='view' ORDER BY name")]
    eq("view count", len(views), 11)
    for v in views:
        check(f"view {v} in summary", v in S["views"])
    eq("db net revenue", con.execute(
        "SELECT SUM(net_revenue_pkr) FROM v_order_money "
        "WHERE status='completed'").fetchone()[0], total(comp, "net"))
    eq("db governed monthly sum", con.execute(
        "SELECT SUM(governed_net_revenue_pkr) FROM v_reports_governed_monthly"
    ).fetchone()[0], total(comp, "net"))
    for row in con.execute("SELECT month, net_revenue_pkr, orders_completed "
                           "FROM v_metric_monthly ORDER BY month"):
        srow = next(m for m in S["monthly"] if m["month"] == row[0])
        eq(f"db {row[0]} net", row[1], srow["net_revenue_pkr"])
        eq(f"db {row[0]} orders", row[2], srow["orders_completed"])
    for step, amount in con.execute(
            "SELECT step, amount_pkr FROM v_reconciliation_bridge"):
        eq(f"db bridge {step}", amount, expected_bridge[step])
    cat_db = {r[0]: r[1] for r in con.execute(
        "SELECT category, SUM(net_revenue_pkr) FROM v_product_metrics "
        "GROUP BY category")}
    for c in S["category_net_revenue"]:
        eq(f"category {c['category']} net", c["net_revenue_pkr"],
           cat_db[c["category"]])
    eq("categories sum to net revenue",
       sum(c["net_revenue_pkr"] for c in S["category_net_revenue"]),
       S["net_revenue_pkr"])
    cust_net = defaultdict(int)
    for m in money.values():
        if m["status"] == "completed":
            cust_net[m["customer_id"]] += m["net"]
    for t in S["top_customers"]:
        eq(f"top customer {t['customer_id']} net", t["net_revenue_pkr"],
           cust_net[t["customer_id"]])
    eq("top customer is max", S["top_customers"][0]["net_revenue_pkr"],
       max(cust_net.values()))
    con.close()

    # ---- catalogue ------------------------------------------------------------
    eq("catalogue metric count", len(catalogue["metrics"]), S["metrics_governed"])
    check("at least 12 metrics", len(catalogue["metrics"]) >= 12)
    ids = [m["metric_id"] for m in catalogue["metrics"]]
    eq("metric ids unique", len(set(ids)), len(ids))
    for m in catalogue["metrics"]:
        for field in ("name", "unit", "grain", "owner", "filters",
                      "formula_sql", "definition", "caveats", "version"):
            check(f"metric {m['metric_id']} has {field}",
                  bool(str(m.get(field, "")).strip()))
        check(f"metric {m['metric_id']} governed", m["status"] == "governed")
    for needed in ("gross_revenue", "net_revenue", "collected_revenue",
                   "aov_net", "orders_completed", "units_sold",
                   "gross_margin", "return_rate", "repeat_customer_rate"):
        check(f"catalogue has {needed}", needed in ids)
    with open(OUT / "metric_catalogue_SAMPLE.csv", newline="",
              encoding="utf-8") as fh:
        cat_csv = list(csv.DictReader(fh))
    eq("catalogue csv rows", len(cat_csv), len(ids))
    for row in cat_csv:
        check(f"catalogue csv {row['metric_id']} owner",
              row["owner"] == next(m["owner"] for m in catalogue["metrics"]
                                   if m["metric_id"] == row["metric_id"]))
    with open(OUT / "reconciliation_SAMPLE.csv", newline="",
              encoding="utf-8") as fh:
        rec_csv = list(csv.DictReader(fh))
    eq("reconciliation csv rows", len(rec_csv), 17)
    for row in rec_csv:
        eq(f"reconciliation csv step {row['step']}", int(row["amount_pkr"]),
           expected_bridge[int(row["step"])])
    with open(OUT / "monthly_metrics_SAMPLE.csv", newline="",
              encoding="utf-8") as fh:
        mon_csv = list(csv.DictReader(fh))
    eq("monthly csv rows", len(mon_csv), 12)
    eq("monthly csv net sum", sum(int(r["net_revenue_pkr"]) for r in mon_csv),
       S["net_revenue_pkr"])

    # ---- workbook (LibreOffice recalc) ---------------------------------------
    from openpyxl import load_workbook
    recalc = OUT / ".recalc" / "kpi_semantic_workbook_SAMPLE.xlsx"
    check("recalc workbook exists (run src/recalc.py)", recalc.exists())
    if recalc.exists():
        wb = load_workbook(recalc, data_only=True)
        eq("workbook sheets", wb.sheetnames,
           ["ReadMe", "KPI_Dashboard", "Metric_Catalogue", "Monthly_Metrics",
            "Reconciliation", "Report_Compare", "Top_Customers", "Method"])
        dash = wb["KPI_Dashboard"]
        eq("wb net revenue", dash["B5"].value, S["net_revenue_pkr"])
        eq("wb gross", dash["B6"].value, S["gross_revenue_pkr"])
        eq("wb discount rate", dash["B8"].value,
           S["discounts_pkr"] / S["gross_revenue_pkr"], 1e-9)
        eq("wb aov", dash["B13"].value, S["aov_net_pkr"], 0.01)
        eq("wb margin pct", dash["B15"].value, S["margin_pct"] / 100, 1e-4)
        eq("wb old gap", dash["B18"].value, S["old_gap_pkr"])
        eq("wb governed gap", dash["B20"].value, 0)
        mm_ws = wb["Monthly_Metrics"]
        eq("wb monthly total net", mm_ws.cell(row=17, column=4).value,
           S["net_revenue_pkr"])
        eq("wb monthly total orders", mm_ws.cell(row=17, column=8).value,
           S["orders_completed"])
        for i, m in enumerate(S["monthly"]):
            eq(f"wb {m['month']} aov formula",
               mm_ws.cell(row=5 + i, column=11).value,
               m["net_revenue_pkr"] / m["orders_completed"], 0.01)
            eq(f"wb {m['month']} margin formula",
               mm_ws.cell(row=5 + i, column=12).value,
               m["gross_margin_pkr"] / m["net_revenue_pkr"], 1e-9)
        rec = wb["Reconciliation"]
        for i, b in enumerate(S["bridge"]):
            eq(f"wb bridge {b['step']} running",
               rec.cell(row=5 + i, column=4).value, b["running_total_pkr"])
        eq("wb bridge unexplained cell", rec.cell(row=23, column=4).value, 0)
        cmp_ws = wb["Report_Compare"]
        eq("wb compare total A", cmp_ws.cell(row=17, column=2).value,
           S["report_a_old_pkr"])
        eq("wb compare total B", cmp_ws.cell(row=17, column=3).value,
           S["report_b_old_pkr"])
        eq("wb compare total governed", cmp_ws.cell(row=17, column=4).value,
           S["net_revenue_pkr"])
        eq("wb compare gap pct", cmp_ws.cell(row=17, column=6).value,
           S["old_gap_pkr"] / S["report_b_old_pkr"], 1e-9)
        cat_ws = wb["Metric_Catalogue"]
        eq("wb catalogue rows", cat_ws.max_row, 4 + len(ids))
        errors = [c.coordinate for ws in wb.worksheets for row in ws.iter_rows()
                  for c in row if isinstance(c.value, str)
                  and c.value.startswith("#")]
        eq("wb formula errors", len(errors), 0)
        raw_wb = load_workbook(OUT / "kpi_semantic_workbook_SAMPLE.xlsx")
        formulas = sum(1 for ws in raw_wb.worksheets for row in ws.iter_rows()
                       for c in row if isinstance(c.value, str)
                       and c.value.startswith("="))
        check("wb has 60+ live formulas", formulas >= 60, f"got {formulas}")

    # ---- PDF + charts + files ---------------------------------------------------
    pdf = OUT / "kpi_semantic_report_SAMPLE.pdf"
    check("pdf exists", pdf.exists() and pdf.stat().st_size > 50_000)
    if pdf.exists():
        data = pdf.read_bytes()
        counts = [int(n) for n in re.findall(rb"/Count (\d+)", data)]
        check("pdf page count 4-8", bool(counts) and 4 <= max(counts) <= 8,
              f"counts {counts}")
    for chart in ("bridge_waterfall.png", "reports_by_month.png",
                  "net_revenue_margin.png", "definition_gap.png"):
        p = OUT / chart
        check(f"chart {chart}", p.exists() and p.stat().st_size > 10_000)
    for rel in ("README.md", "PACKAGE-NOTE.md", "docs/method.md",
                "data/README.md", "data/schema.sql", "requirements.txt",
                ".gitignore", "LICENSE", "semantic/metric_catalogue.json",
                "sql/analysis_queries.sql"):
        check(f"file {rel}", (ROOT / rel).exists())
    gitignore = (ROOT / ".gitignore").read_text(encoding="utf-8")
    check("gitignore covers .db", "*.db" in gitignore or ".db" in gitignore)
    check("gitignore covers recalc", ".recalc" in gitignore)
    eq("LICENSE bytes", (ROOT / "LICENSE").stat().st_size, 270)
    for sql_file in sorted((ROOT / "semantic").glob("*.sql")):
        text = sql_file.read_text(encoding="utf-8")
        check(f"semantic {sql_file.name} creates view",
              "CREATE VIEW" in text)
        check(f"semantic {sql_file.name} has SAMPLE/governance comment",
              text.strip().startswith("--"))

    if not CLIENT:
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        for label, value in (("report A", S["report_a_old_pkr"]),
                             ("report B", S["report_b_old_pkr"]),
                             ("gap", S["old_gap_pkr"]),
                             ("net revenue", S["net_revenue_pkr"]),
                             ("gross", S["gross_revenue_pkr"]),
                             ("margin", S["gross_margin_pkr"]),
                             ("outstanding", S["outstanding_pkr"])):
            check(f"README {label} number matches summary",
                  f"{value:,}" in readme)
        check("README says SAMPLE", "SAMPLE" in readme)
        check("README says fictional", "fictional" in readme.lower())
        package = (ROOT / "PACKAGE-NOTE.md").read_text(encoding="utf-8")
        for tier in ("$20", "$65", "$140"):
            check(f"PACKAGE-NOTE tier {tier}", tier in package)
        manifest = json.loads((RAW / "data_manifest.json").read_text(
            encoding="utf-8"))
        eq("manifest duplicate orders", manifest["planted_traps"]
           ["duplicate_order_rows"], len(orders_raw) - len(orders))
        eq("manifest duplicate payments", manifest["planted_traps"]
           ["duplicate_payment_rows"], len(payments_raw) - len(payments))

    print(f"\nP46 checks: {passed} passed, {failed} failed")
    if failures:
        print("Failures:")
        for f in failures[:30]:
            print(" -", f)
        sys.exit(1)


if __name__ == "__main__":
    main()
