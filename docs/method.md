# P46 Method — KPI definitions & semantic layer (run-book)

SAMPLE business: Neelum General Wholesale, Muzaffarabad (fictional).
The rules below are the deliverable; the numbers prove they work.

## The governance rules

1. **One definition per metric.** If two teams need different things,
   they get two differently named metrics (net revenue vs collected
   revenue), never one word with two meanings.
2. **Every metric has an owner and a version.** The owner approves
   changes; a change bumps the version in
   `semantic/metric_catalogue.json` and the bridge is re-run so the
   effect of the change is a named number, not a surprise.
3. **Definitions live in code, once.** The catalogue states the
   formula; `semantic/*.sql` implements it; reports and the workbook
   read the views/exports. Nobody re-derives revenue in a spreadsheet.
4. **Accrual and cash are separate metrics.** Net revenue (accrual,
   order month) and collected revenue (cash, payment month, stated
   cut-off) are both governed and both reported. Comparing them
   directly is the original sin this pack exists to stop.
5. **Timezone and cut-off are part of the definition.** Business
   month = PKT order month. Cash is stated at 2026-11-30; later cash
   is its own bridge line.
6. **Raw stays raw.** Duplicate order/payment rows remain in the raw
   tables; deduplication (latest `ingested_at` wins per business
   key, later-landed row wins a same-second tie) is a governed
   view, so the size of the duplicate problem stays measurable
   instead of being silently cleaned away. Tables without an
   ingestion timestamp (customers, products, lines, returns) absorb
   identical re-landed rows in the loader; a conflicting duplicate,
   an unknown customer/product/order reference, an ungoverned
   status/kind, or a bad number/date fails cleanly with the file
   and line named, and the last good database is left untouched.
7. **Every month any report can see gets a row.** The monthly view
   unions order months (PKT), cash months and old-Report-A months
   (UTC), so monthly columns always sum to the period totals.

## How the bridge is built

Start from Report A exactly as Sales computed it (raw join, gross +
tax, all statuses, UTC month). Remove, in order: duplicate rows,
cancelled, fully returned, pending, discounts, tax, partial returns.
That lands on governed net revenue. Then add tax charged and
delivery, subtract cash after the cut-off and still-outstanding
balances, add cash held on non-sales orders. That lands exactly on
Report B (net cash). Every step is one SQL expression over
`v_order_money`; there is no plug line. If a future month does not
reconcile, a definition has drifted — that is the alarm working.

## Adding or changing a metric

1. Write the catalogue entry first (definition, formula, grain,
   filters, owner, caveats) and bump the catalogue version.
2. Implement or amend the view; never patch a report directly.
3. Re-run `python3 src/run_all.py`; checks must pass, including the
   independent recompute and workbook recalculation.
4. If the change moves a headline, add the movement as a named
   bridge-style line in the release note.

## Honest limits

- SAMPLE data, one fictional business, 12 months, PKR, whole rupees.
- A governance starting set, not accounting/tax advice.
- Deduplication assumes a stable business key and an ingestion
  timestamp; without them, agree the rule with the client first.
- The cash cut-off (2026-11-30 in this SAMPLE) is part of the
  governed definition: change it in the catalogue and the semantic
  SQL together, then re-run the bridge.
- Definitions prove consistency, not correctness of policy: whether
  delivery fees *should* be revenue is a business decision the
  catalogue records, not one the SQL can make.
