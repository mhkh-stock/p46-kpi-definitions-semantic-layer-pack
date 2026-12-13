#!/usr/bin/env python3
"""P46 analysis: headline numbers from the semantic views only.

Writes outputs/semantic_summary.json (every other deliverable reads
it), outputs/metric_catalogue_SAMPLE.csv/.json,
outputs/reconciliation_SAMPLE.csv and outputs/monthly_metrics_SAMPLE.csv.
No metric is re-derived here: if it is not in a semantic view or the
catalogue, it does not get reported.

Run: python3 src/analysis.py [--client]   (after src/build_db.py)
"""
import calendar
import csv
import json
import sys
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs"


def q1(con, sql, args=()):
    return con.execute(sql, args).fetchone()[0]


def rows(con, sql, args=()):
    cur = con.execute(sql, args)
    cols = [d[0] for d in cur.description]
    return [dict(zip(cols, r)) for r in cur.fetchall()]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(ROOT / "data" / "processed" / "semantic.db")
    client = "--client" in sys.argv
    manifest_path = ROOT / "data" / "raw" / "data_manifest.json"
    manifest = (json.loads(manifest_path.read_text(encoding="utf-8"))
                if manifest_path.exists() and not client else {})
    catalogue = json.loads((ROOT / "semantic" / "metric_catalogue.json")
                           .read_text(encoding="utf-8"))

    comp = "FROM v_order_money WHERE status='completed'"
    s = {}
    s["sample"] = not client
    s["business"] = ("Client business (client data)" if client else
                     "Neelum General Wholesale, Muzaffarabad (FICTIONAL)")
    s["reporting_cutoff_pkt"] = catalogue["reporting_cutoff_pkt"]
    first_month, last_month = con.execute(
        "SELECT MIN(order_month_pkt), MAX(order_month_pkt) "
        "FROM v_orders_deduped").fetchone()
    if first_month is None:
        print("FAIL: no orders in the data -- governed headlines are "
              "undefined", file=sys.stderr)
        raise SystemExit(1)
    y, m = int(last_month[:4]), int(last_month[5:7])
    s["period_pkt"] = [f"{first_month}-01",
                       f"{last_month}-{calendar.monthrange(y, m)[1]:02d}"]
    s["orders_raw_rows"] = q1(con, "SELECT COUNT(*) FROM orders")
    s["orders_deduped"] = q1(con, "SELECT COUNT(*) FROM v_orders_deduped")
    s["payments_raw_rows"] = q1(con, "SELECT COUNT(*) FROM payments")
    s["payments_deduped"] = q1(con, "SELECT COUNT(*) FROM v_payments_deduped")
    s["order_lines"] = q1(con, "SELECT COUNT(*) FROM order_items")
    s["customers"] = q1(con, "SELECT COUNT(*) FROM customers")
    s["products"] = q1(con, "SELECT COUNT(*) FROM products")
    s["status_counts"] = {status: 0 for status in
                          ("completed", "cancelled", "pending", "returned")}
    s["status_counts"].update({r["status"]: r["n"] for r in rows(
        con, "SELECT status, COUNT(*) n FROM v_orders_deduped GROUP BY status")})
    if not s["status_counts"]["completed"]:
        print("FAIL: no completed orders -- governed headlines are "
              "undefined", file=sys.stderr)
        raise SystemExit(1)
    s["gross_revenue_pkr"] = q1(con, f"SELECT SUM(gross_pkr) {comp}")
    s["discounts_pkr"] = q1(con, f"SELECT SUM(discount_pkr) {comp}")
    s["net_revenue_pkr"] = q1(con, f"SELECT SUM(net_revenue_pkr) {comp}")
    s["tax_net_pkr"] = q1(con, f"SELECT SUM(tax_net_pkr) {comp}")
    s["delivery_fees_pkr"] = q1(con, f"SELECT SUM(delivery_fee_pkr) {comp}")
    s["invoiced_total_pkr"] = q1(con, f"SELECT SUM(invoiced_total_pkr) {comp}")
    s["orders_completed"] = s["status_counts"]["completed"]
    s["units_sold_net"] = q1(con, f"SELECT SUM(qty-returned_qty) {comp}")
    s["gross_margin_pkr"] = q1(
        con, f"SELECT SUM(net_revenue_pkr-cogs_net_pkr) {comp}")
    s["collected_cash_pkr"] = q1(
        con, "SELECT COALESCE(SUM(report_b_revenue_pkr),0) FROM v_report_b_old_monthly")
    s["report_a_old_pkr"] = q1(
        con, "SELECT COALESCE(SUM(report_a_revenue_pkr),0) FROM v_report_a_old_monthly")
    s["report_b_old_pkr"] = s["collected_cash_pkr"]
    s["old_gap_pkr"] = s["report_a_old_pkr"] - s["report_b_old_pkr"]
    s["old_gap_pct_of_b"] = (round(100 * s["old_gap_pkr"] / s["report_b_old_pkr"], 2)
                             if s["report_b_old_pkr"] else 0.0)
    s["governed_gap_pkr"] = q1(
        con, "SELECT COALESCE(SUM(governed_net_revenue_pkr),0) "
             "FROM v_reports_governed_monthly") - s["net_revenue_pkr"]
    s["cash_completed_cutoff_pkr"] = q1(
        con, f"SELECT SUM(cash_at_cutoff_pkr) {comp}")
    s["cash_after_cutoff_pkr"] = q1(
        con, "SELECT SUM(cash_after_cutoff_pkr) FROM v_order_money")
    s["outstanding_pkr"] = s["invoiced_total_pkr"] - q1(
        con, f"SELECT SUM(cash_at_cutoff_pkr+cash_after_cutoff_pkr) {comp}")
    s["refunds_at_cutoff_pkr"] = q1(
        con, "SELECT SUM(refunds_at_cutoff_pkr) FROM v_order_money")
    s["returned_value_pkr"] = q1(
        con, "SELECT SUM(returned_excl_tax_pkr) FROM v_order_money "
             "WHERE status IN ('completed','returned')")
    s["discount_rate_pct"] = (round(100 * s["discounts_pkr"] / s["gross_revenue_pkr"], 2)
                              if s["gross_revenue_pkr"] else 0.0)
    s["margin_pct"] = (round(100 * s["gross_margin_pkr"] / s["net_revenue_pkr"], 2)
                       if s["net_revenue_pkr"] else 0.0)
    s["aov_net_pkr"] = round(s["net_revenue_pkr"] / s["orders_completed"], 2)
    s["collection_rate_pct"] = (
        round(100 * s["cash_completed_cutoff_pkr"] / s["invoiced_total_pkr"], 2)
        if s["invoiced_total_pkr"] else 0.0)
    sold_value = q1(con, "SELECT SUM(gross_pkr-discount_pkr) FROM v_order_money "
                         "WHERE status IN ('completed','returned')")
    s["return_rate_pct"] = (round(100 * s["returned_value_pkr"] / sold_value, 2)
                            if sold_value else 0.0)
    s["cancellation_rate_pct"] = round(
        100 * s["status_counts"]["cancelled"] / s["orders_deduped"], 2)
    s["active_customers"] = q1(
        con, "SELECT COUNT(*) FROM v_customer_metrics WHERE orders_completed>0")
    s["repeat_customers"] = q1(
        con, "SELECT COUNT(*) FROM v_customer_metrics WHERE orders_completed>=2")
    s["repeat_customer_rate_pct"] = (
        round(100 * s["repeat_customers"] / s["active_customers"], 2)
        if s["active_customers"] else 0.0)
    s["month_boundary_orders"] = q1(
        con, "SELECT COUNT(*) FROM v_orders_deduped "
             "WHERE order_month_pkt <> order_month_utc")
    s["month_boundary_value_pkr"] = q1(
        con, "SELECT COALESCE(SUM(gross_pkr+tax_pkr),0) FROM v_order_money "
             "WHERE order_month_pkt <> order_month_utc")
    s["duplicate_order_value_pkr"] = q1(
        con, "SELECT amount_pkr FROM v_reconciliation_bridge WHERE step=2") * -1
    s["duplicate_payment_value_pkr"] = q1(
        con, "SELECT (SELECT SUM(CASE WHEN kind='refund' THEN -amount_pkr "
             "ELSE amount_pkr END) FROM payments) - "
             "(SELECT SUM(signed_amount_pkr) FROM v_payments_deduped)")
    s["metrics_governed"] = len(catalogue["metrics"])
    s["views"] = [r[0] for r in con.execute(
        "SELECT name FROM sqlite_master WHERE type='view' ORDER BY name")]
    s["planted_traps"] = manifest.get("planted_traps", {})

    bridge = rows(con, "SELECT step, component, amount_pkr, kind "
                       "FROM v_reconciliation_bridge ORDER BY step")
    running = 0
    for b in bridge:
        if b["kind"] == "start":
            running = b["amount_pkr"]
        elif b["kind"] == "adjust":
            running += b["amount_pkr"]
        b["running_total_pkr"] = running
    s["bridge"] = bridge
    s["bridge_unexplained_pkr"] = bridge[-1]["running_total_pkr"] - s["report_b_old_pkr"]

    monthly = rows(con, "SELECT * FROM v_metric_monthly ORDER BY month")
    old_a = {r["month"]: r["report_a_revenue_pkr"] for r in rows(
        con, "SELECT * FROM v_report_a_old_monthly")}
    old_b = {r["month"]: r["report_b_revenue_pkr"] for r in rows(
        con, "SELECT * FROM v_report_b_old_monthly")}
    for m in monthly:
        m["report_a_old_pkr"] = old_a.get(m["month"], 0)
        m["report_b_old_pkr"] = old_b.get(m["month"], 0)
    s["monthly"] = monthly
    s["category_net_revenue"] = rows(
        con, "SELECT category, SUM(net_revenue_pkr) net_revenue_pkr, "
             "SUM(gross_margin_pkr) gross_margin_pkr, "
             "SUM(units_sold_net) units_sold_net FROM v_product_metrics "
             "GROUP BY category ORDER BY net_revenue_pkr DESC")
    s["top_customers"] = rows(
        con, "SELECT customer_id, segment, city, orders_completed, "
             "net_revenue_pkr, outstanding_pkr FROM v_customer_metrics "
             "ORDER BY net_revenue_pkr DESC LIMIT 10")
    con.close()

    (OUT / "semantic_summary.json").write_text(
        json.dumps(s, indent=2) + "\n", encoding="utf-8")
    with open(OUT / "reconciliation_SAMPLE.csv", "w", newline="",
              encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(bridge[0]))
        w.writeheader(); w.writerows(bridge)
    with open(OUT / "monthly_metrics_SAMPLE.csv", "w", newline="",
              encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(monthly[0]))
        w.writeheader(); w.writerows(monthly)
    with open(OUT / "metric_catalogue_SAMPLE.csv", "w", newline="",
              encoding="utf-8") as fh:
        fields = ["metric_id", "name", "unit", "grain", "owner", "filters",
                  "formula_sql", "definition", "caveats", "version",
                  "source_view", "status"]
        w = csv.DictWriter(fh, fieldnames=fields)
        w.writeheader()
        for metric in catalogue["metrics"]:
            w.writerow({f: metric[f] for f in fields})
    (OUT / "metric_catalogue_SAMPLE.json").write_text(
        json.dumps(catalogue, indent=2) + "\n", encoding="utf-8")
    print(f"Report A old PKR {s['report_a_old_pkr']:,} | "
          f"Report B old PKR {s['report_b_old_pkr']:,} | "
          f"gap PKR {s['old_gap_pkr']:,} ({s['old_gap_pct_of_b']}%)")
    print(f"governed net revenue PKR {s['net_revenue_pkr']:,} | "
          f"bridge unexplained PKR {s['bridge_unexplained_pkr']}")


if __name__ == "__main__":
    main()
