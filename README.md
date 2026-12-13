# P46 — KPI Definitions & Semantic Layer Pack: why two reports showed two different revenues

**Client (SAMPLE):** Neelum General Wholesale, Muzaffarabad — fictional
general wholesale business · **Period:** 2025-12-01 → 2026-11-30,
12 months · **Built:** 19 governed metrics, 11 semantic SQL views, a
17-step reconciliation bridge · **Status: SAMPLE delivery on DEMO data**
**Tools:** Python · SQL (SQLite) · Excel (live formulas) · reportlab ·
matplotlib
**Deliverable:** `outputs/kpi_semantic_workbook_SAMPLE.xlsx` +
`outputs/kpi_semantic_report_SAMPLE.pdf` + semantic views + metric
catalogue (CSV/JSON) + reconciliation CSV — a governed metric layer,
not another report

> ⚠️ **What this is and is not.** Neelum General Wholesale is a
> fictional business and the 3,540 orders are demo data, generated
> (seed 46) with planted definitional traps: cancelled/pending/
> returned orders, discounts, category tax, partial returns, partial
> and unpaid payments, duplicate rows, and month-boundary timestamps.
> No real business, person, phone or email is involved, and this is
> never claimed as real client work. The method — one governed
> definition per metric, implemented once, reconciled to the rupee —
> is the product.

## Business question it answers

> "Sales says revenue was PKR 138 million. Finance says PKR 100
> million. Both swear their spreadsheet is right. Who is lying?"

Nobody. They were answering different questions with the same word.
This pack proves it rupee by rupee, then ends the argument: one
catalogue of governed definitions, implemented once as SQL views
that every report reads.

## Findings (computed from the SAMPLE warehouse)

- **The old gap: PKR 37,859,938 (37.8% of Finance's number).**
  Report A (Sales, old) = **PKR 138,017,438**: gross list price +
  tax, every status, duplicate rows counted, month by UTC. Report B
  (Finance, old) = **PKR 100,157,500**: net cash collected by
  2026-11-30, month by payment date.
- **The governed number both reports now read: net revenue
  PKR 99,412,670** — gross PKR 109,748,745 minus discounts
  PKR 7,065,966 (6.44%) minus partial returns, excl. tax and
  delivery, completed orders only, PKT order month. Rebuilt on it,
  the two reports agree exactly: **gap PKR 0**.
- **Every rupee of the old gap is named** in the 17-step bridge
  (`outputs/reconciliation_SAMPLE.csv`): tax counted as revenue
  −PKR 14,713,278; discounts never deducted −PKR 7,065,966;
  cancelled orders −PKR 5,613,564; pending −PKR 3,685,722; fully
  returned −PKR 3,048,866; partial returns −PKR 3,270,109; duplicate
  order rows −PKR 1,207,263 — landing on governed net revenue — then
  back to cash: +tax charged PKR 14,208,048, +delivery PKR 408,050,
  −cash after the cut-off PKR 4,116,294, −still outstanding
  PKR 11,023,270, +cash held on cancelled/pending/returned orders
  PKR 56,373 / 485,121 / 726,802 — landing exactly on Report B.
  Unexplained: **PKR 0**. No "other / rounding" line.
- **Cash is a separate governed fact, not revenue.** Collection rate
  86.72% of invoiced PKR 114,028,768; PKR 11,023,270 still
  outstanding; refunds at cut-off PKR 6,541,153; PKR 4,070,292 of net
  cash movements landed after the cut-off and are named, not hidden.
- **The quiet traps matter too.** 45 duplicate order rows inflated
  Report A by PKR 1,207,263; 28 duplicate payment rows would inflate
  a raw cash sum by PKR 834,502; 34 orders placed just after midnight
  PKT on the 1st fell into the previous month in the UTC report.
- **Governed KPIs:** 3,221 completed orders, 78,193 units (net),
  AOV PKR 30,863.91, gross margin PKR 31,431,118 (31.62%), return
  rate 5.51% (value), cancellation rate 4.41%, repeat customer rate
  78.97% (368 of 466 active customers). Top category Electrical
  (PKR 34,950,470 net).

## The method (plainly stated)

**Define once:** `semantic/01–02` deduplicate (latest `ingested_at`
wins per business key, later-landed row wins a same-second tie;
identical re-landed customer/product/line/return rows are absorbed
by the loader, conflicting duplicates and unknown references fail
cleanly before anything is written); `03–04` define line and order money in one
place; `05–09` expose monthly metrics, the two old reports, the
bridge, and customer/product views. **Catalogue:** 19 metrics in
`semantic/metric_catalogue.json`, each with formula, grain, filters,
owner, version and caveats; the CSV/JSON exports and workbook sheet
are generated from that one source so docs cannot drift from code.
**Separate accrual from cash:** net revenue and collected revenue are
both governed and never compared as the same number. **Verify:**
`src/checks.py` recomputes everything from the raw CSVs without SQL,
re-derives the bridge, and recalculates the workbook in LibreOffice.

**Limits, stated upfront:** SAMPLE data, one fictional business,
12 months, PKR only, whole rupees. This is a governance starting
set, not accounting or tax advice — the client's accountant confirms
tax treatment. If a client's source has no stable order key or no
ingestion timestamp, the deduplication rule is agreed before
building. `--client` rebuilds from client-shaped CSVs (any month
count; period, business and labels are computed from the data, not
typed) and runs the generic checks. The cash cut-off is a governed
definition: it lives in `semantic/metric_catalogue.json`
(`reporting_cutoff_pkt`) and the semantic SQL, and is changed in
both together for a client period.

## What is inside

| File | What it does |
|---|---|
| `outputs/kpi_semantic_workbook_SAMPLE.xlsx` | The deliverable: ReadMe + KPI_Dashboard (live formulas) + Metric_Catalogue (19) + Monthly_Metrics + Reconciliation (live running bridge) + Report_Compare + Top_Customers + Method |
| `outputs/kpi_semantic_report_SAMPLE.pdf` | The deliverable: 6-page report — the disagreement, bridge, catalogue, months, method/limits |
| `outputs/bridge_waterfall.png` | Waterfall: Report A → governed net revenue → Report B |
| `outputs/reports_by_month.png` | Old A vs old B vs governed, by month |
| `outputs/net_revenue_margin.png` / `definition_gap.png` | Governed revenue + margin %; size of each definitional difference |
| `outputs/metric_catalogue_SAMPLE.csv` / `.json` | The 19 governed definitions as data |
| `outputs/reconciliation_SAMPLE.csv` | All 17 bridge steps with running totals |
| `outputs/monthly_metrics_SAMPLE.csv` | 12 governed months + old-report columns |
| `outputs/semantic_summary.json` | Machine-readable headline numbers — every other file reads it |
| `semantic/01–09_*.sql` (9 files, 11 views) | The semantic layer: dedupe → order money → metrics/reports/bridge |
| `semantic/metric_catalogue.json` | Catalogue source of truth (owner, version, formula, grain, filters) |
| `data/raw/*_SAMPLE.csv` | SAMPLE sources: customers, products, orders, items, returns, payments (see `data/README.md`) |
| `data/processed/semantic.db` | Built database (SQLite — generated locally; NOT stored in the repo) |
| `data/schema.sql` | Raw source DDL as landed |
| `sql/analysis_queries.sql` | 10 queries, all reading the semantic views |
| `docs/method.md` | Run-book: governance rules, bridge logic, limits |
| `src/generate_data.py` | Makes the SAMPLE files (seed 46; NOT run on a real client) |
| `src/build_db.py` / `analysis.py` | Schema → load → views; headlines → summary JSON + CSV exports |
| `src/build_charts.py` / `build_workbook.py` / `build_report.py` | 4 charts; workbook with live formulas; PDF report |
| `src/recalc.py` | Recalculates the workbook in LibreOffice (headless) |
| `src/checks.py` | Verification suite — independent recompute incl. LibreOffice recalc |
| `src/run_all.py` | One-command rebuild + checks (`--client` skips SAMPLE generation) |
| `requirements.txt` | Pinned: `openpyxl==3.1.2`, `reportlab==5.0.1`, `matplotlib==3.8.4`, `numpy==1.26.4` (Python 3.12) |

## How it fits together

```
raw sources ──▶ dedupe views ──▶ order-money view ──▶ monthly / customer / product metrics
     │                                                        │
     └──▶ old Report A + old Report B ──▶ 17-step bridge ─────┘
              catalogue (19 owned, versioned definitions) governs every view
```

## Rebuild

```
python3 src/run_all.py
```
