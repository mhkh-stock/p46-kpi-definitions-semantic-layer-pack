# P46 — Package Note (Fiverr-ready)

**Gig title:** I will end your "two different revenues" argument — governed KPI definitions, a semantic layer, and a rupee-by-rupee reconciliation

**What the client gets:** one governed definition per metric instead
of every team quietly computing "revenue" their own way: a metric
catalogue (formula, grain, filters, owner, version, caveats) for
their core KPIs; those definitions implemented once as SQL views (the
semantic layer) that every report reads, with deduplication, timezone
and cut-off rules stated in code; their two disagreeing reports
rebuilt exactly as each team computed them, then reconciled step by
step so every rupee of the gap is named — tax counted as revenue,
discounts never deducted, cancelled/returned orders, duplicates,
unpaid balances, cash timing; both reports rebuilt on the governed
definitions and agreeing exactly; an Excel workbook with live-formula
KPIs, the catalogue, the monthly metrics and the bridge; and a PDF
report their managers can actually read. Accrual revenue and
collected cash are governed as separate metrics and never mixed.

**Honest note (in the repo, stated plainly):** this is a sample
delivery on synthetic data — Neelum General Wholesale, a fictional
business, 12 months, 3,540 orders, with the definitional traps
planted on purpose. The skill and the method are real, the business
is not. The sample proves the method works: Report A PKR 138,017,438
vs Report B PKR 100,157,500 (gap PKR 37,859,938, 37.8%) reconciled
through 17 named steps to governed net revenue PKR 99,412,670 with
PKR 0 unexplained, 19 governed metrics, and a full independent
verification suite passing, including LibreOffice recalculation of
the workbook formulas.

## Tiers (Hashir's band)

| Tier | Price | Delivery | Includes |
|---|---|---|---|
| Basic | $20 | 2 days | Metric catalogue for up to 10 core KPIs (definition, formula, grain, filters, owner) + the two disagreeing reports reconciled step by step in Excel, with the gap fully explained |
| Standard | $65 | 4 days | Everything in Basic + up to 20 governed metrics implemented as SQL semantic views on their data, deduplication/timezone/cut-off rules in code, live-formula workbook (dashboard, catalogue, monthly metrics, bridge), 3+ charts, PDF report |
| Premium | $140 | 6 days | Everything in Standard + customer/product metric views, a governance run-book (how definitions change: owner, version, re-reconciliation) so their team can extend it, worked rebuild of both team reports on the governed layer, and 1 revision round |

**What's NOT included:** accounting or tax advice (their accountant
confirms tax treatment; this pack governs definitions, it does not
set tax policy); BI dashboard building on top of the semantic layer
(a separate service); fixing the source-system defects the
reconciliation exposes (duplicate feeds, missing keys — the bridge
is the fix list; source fixes are their IT step or a follow-on
order); warehouse/platform migration.

**Delivery time note:** counts from the day the client shares their
order/payment extracts plus both teams' current report definitions
(or the spreadsheets/SQL behind them) — not from order placement. If
a source has no stable order key or ingestion timestamp, the
deduplication rule is agreed before building, not discovered after.

**Proof this service works:** this repo's SAMPLE — a 37.8% revenue
disagreement explained to PKR 0 unexplained across 17 named steps,
19 owned/versioned metric definitions implemented as 11 SQL views,
duplicate-row and month-boundary traps quantified (PKR 1,207,263 and
34 orders), a workbook whose live formulas were recalculated in
LibreOffice with zero error values, and every headline independently
recomputed from the raw data by the verification suite.
