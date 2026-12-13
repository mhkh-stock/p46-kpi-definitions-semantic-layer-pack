# P46 data (SAMPLE)

All files are synthetic SAMPLE data for Neelum General Wholesale,
Muzaffarabad — a fictional business. Generated deterministically by
`src/generate_data.py` (seed 46). Money is whole PKR. The built
SQLite database (`data/processed/semantic.db`) is generated locally
and is NOT stored in the repo; rebuild it with `src/build_db.py`.

| File | Rows (raw) | What it is |
|---|---:|---|
| `raw/customers_SAMPLE.csv` | 650 | Customers (retail/wholesale), names labelled SAMPLE |
| `raw/products_SAMPLE.csv` | 60 | Products, 6 categories, list price, cost, tax rate (0/5/18%) |
| `raw/orders_SAMPLE.csv` | 3,585 | Orders incl. 45 duplicate rows (same `order_id`, later `ingested_at`); statuses completed/cancelled/pending/returned; PKT and UTC timestamps |
| `raw/order_items_SAMPLE.csv` | 9,300 | Lines: qty, unit price, line discount, line tax |
| `raw/returns_SAMPLE.csv` | 613 | Return lines: qty, refund excl. tax, refund tax |
| `raw/payments_SAMPLE.csv` | 3,914 | Payments/refunds incl. 28 duplicate rows; partial, unpaid, advances, pending refunds, post-cut-off cash |
| `raw/data_manifest.json` | — | Seed, period, row counts, planted-trap counts |
| `schema.sql` | — | Raw DDL exactly as landed (no PKs: duplicates are real in the feed) |

Period: 2025-12-01 → 2026-11-30 (PKT). Reporting cut-off for cash:
2026-11-30. Planted traps are listed in the manifest and quantified
in the reconciliation bridge — they are the point of the sample, not
data errors to hide.
