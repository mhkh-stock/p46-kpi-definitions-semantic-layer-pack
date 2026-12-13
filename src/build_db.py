#!/usr/bin/env python3
"""Build the P46 SQLite database: schema -> raw CSVs -> semantic views.

The .db is a local build artefact (rebuildable, gitignored, never
uploaded). The semantic views in semantic/*.sql are applied in
filename order and are the single source of truth for every metric.

Loading is defensive because client extracts are messy: every input
file is validated before anything is written (exact columns, typed
numbers/dates, governed status/kind values, referential integrity),
identical re-landed rows in the dimension/line tables are absorbed
(conflicting duplicates fail cleanly), and the database is built to
a temporary file and swapped in only on success -- a bad extract
never destroys the last good database.

Run: python3 src/build_db.py
Output: data/processed/semantic.db
"""
import csv
import sqlite3
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "data" / "processed" / "semantic.db"

# table -> (columns, int fields, float fields, date fields, datetime fields)
SPEC = {
    "customers": (["customer_id", "customer_name", "segment", "city",
                   "joined_date"], [], [], ["joined_date"], []),
    "products": (["product_id", "product_name", "category",
                  "list_price_pkr", "cost_pkr", "tax_rate"],
                 ["list_price_pkr", "cost_pkr"], ["tax_rate"], [], []),
    "orders": (["order_id", "customer_id", "ordered_at_pkt",
                "ordered_at_utc", "status", "channel",
                "delivery_fee_pkr", "ingested_at"],
               ["delivery_fee_pkr"], [],
               [], ["ordered_at_pkt", "ordered_at_utc", "ingested_at"]),
    "order_items": (["item_id", "order_id", "product_id", "qty",
                     "unit_price_pkr", "discount_pkr", "tax_pkr"],
                    ["qty", "unit_price_pkr", "discount_pkr", "tax_pkr"],
                    [], [], []),
    "returns": (["return_id", "item_id", "order_id", "returned_qty",
                 "refund_excl_tax_pkr", "refund_tax_pkr",
                 "returned_at_pkt"],
                ["returned_qty", "refund_excl_tax_pkr", "refund_tax_pkr"],
                [], [], ["returned_at_pkt"]),
    "payments": (["payment_id", "order_id", "paid_at_pkt", "amount_pkr",
                  "kind", "method", "ingested_at"],
                 ["amount_pkr"], [], [], ["paid_at_pkt", "ingested_at"]),
}
# Tables with no ingestion timestamp: an identical re-landed row is
# absorbed, a conflicting row under the same key fails cleanly.
KEYS = {"customers": "customer_id", "products": "product_id",
        "order_items": "item_id", "returns": "return_id"}
STATUSES = {"completed", "cancelled", "pending", "returned"}
KINDS = {"payment", "refund"}


def fail(msg):
    print(f"FAIL: {msg}", file=sys.stderr)
    raise SystemExit(1)


def load(table):
    cols, ints, floats, dates, stamps = SPEC[table]
    path = ROOT / "data" / "raw" / f"{table}_SAMPLE.csv"
    if not path.exists():
        fail(f"missing input file {path.relative_to(ROOT)} -- "
             "previous database left untouched")
    with open(path, newline="", encoding="utf-8-sig") as fh:
        reader = csv.DictReader(fh)
        if reader.fieldnames is None:
            fail(f"{path.name}: empty file (no header row)")
        got = [c.strip() for c in reader.fieldnames]
        if sorted(got) != sorted(cols) or len(set(got)) != len(got):
            fail(f"{path.name}: columns {got} do not match the expected "
                 f"{cols} (missing/extra/renamed column)")
        rows = []
        for lineno, raw in enumerate(reader, start=2):
            row = {c: (raw[c].strip() if isinstance(raw[c], str)
                       else raw[c]) for c in cols}
            for c in cols:
                if row[c] is None or row[c] == "":
                    fail(f"{path.name} line {lineno}: empty {c}")
            for c in ints:
                try:
                    row[c] = int(row[c])
                except ValueError:
                    fail(f"{path.name} line {lineno}: {c}={row[c]!r} "
                         "is not a whole number")
            for c in floats:
                try:
                    row[c] = float(row[c])
                except ValueError:
                    fail(f"{path.name} line {lineno}: {c}={row[c]!r} "
                         "is not a number")
            for c, fmt in [(c, "%Y-%m-%d") for c in dates] + \
                    [(c, "%Y-%m-%d %H:%M:%S") for c in stamps]:
                try:
                    datetime.strptime(row[c], fmt)
                except ValueError:
                    fail(f"{path.name} line {lineno}: {c}={row[c]!r} "
                         f"is not a valid {fmt} value")
            rows.append(row)
    return rows


def validate(data):
    def bad(msg):
        fail(msg)
    for p in data["products"]:
        if p["list_price_pkr"] < 0 or p["cost_pkr"] < 0:
            bad(f"products: negative price/cost for {p['product_id']}")
        if not 0 <= p["tax_rate"] <= 1:
            bad(f"products: tax_rate {p['tax_rate']} out of range "
                f"for {p['product_id']}")
    for o in data["orders"]:
        if o["status"] not in STATUSES:
            bad(f"orders: status {o['status']!r} on {o['order_id']} is "
                f"not a governed status {sorted(STATUSES)} -- agree "
                "the definition before building")
        if o["delivery_fee_pkr"] < 0:
            bad(f"orders: negative delivery fee on {o['order_id']}")
    for i in data["order_items"]:
        if i["qty"] <= 0:
            bad(f"order_items: qty must be positive on {i['item_id']}")
        if min(i["unit_price_pkr"], i["discount_pkr"], i["tax_pkr"]) < 0:
            bad(f"order_items: negative money on {i['item_id']}")
        if i["discount_pkr"] > i["qty"] * i["unit_price_pkr"]:
            bad(f"order_items: discount exceeds gross on {i['item_id']}")
    for r in data["returns"]:
        if r["returned_qty"] <= 0 or min(r["refund_excl_tax_pkr"],
                                         r["refund_tax_pkr"]) < 0:
            bad(f"returns: bad qty/refund on {r['return_id']}")
    for p in data["payments"]:
        if p["kind"] not in KINDS:
            bad(f"payments: kind {p['kind']!r} on {p['payment_id']} is "
                f"not a governed kind {sorted(KINDS)}")
        if p["amount_pkr"] <= 0:
            bad(f"payments: amount must be positive on {p['payment_id']}")
    customers = {c["customer_id"] for c in data["customers"]}
    products = {p["product_id"] for p in data["products"]}
    orders = {o["order_id"] for o in data["orders"]}
    items = {i["item_id"]: i for i in data["order_items"]}
    for o in data["orders"]:
        if o["customer_id"] not in customers:
            bad(f"orders: {o['order_id']} names unknown customer "
                f"{o['customer_id']} -- it would vanish from the "
                "customer metrics")
    for i in data["order_items"]:
        if i["order_id"] not in orders:
            bad(f"order_items: {i['item_id']} names unknown order "
                f"{i['order_id']}")
        if i["product_id"] not in products:
            bad(f"order_items: {i['item_id']} names unknown product "
                f"{i['product_id']} -- the line would be silently "
                "dropped from every metric")
    for p in data["payments"]:
        if p["order_id"] not in orders:
            bad(f"payments: {p['payment_id']} names unknown order "
                f"{p['order_id']} -- its cash could not be reconciled")
    ret_qty, ret_val = {}, {}
    for r in data["returns"]:
        if r["item_id"] not in items:
            bad(f"returns: {r['return_id']} names unknown item "
                f"{r['item_id']}")
        if items[r["item_id"]]["order_id"] != r["order_id"]:
            bad(f"returns: {r['return_id']} order {r['order_id']} does "
                f"not match its item's order "
                f"{items[r['item_id']]['order_id']}")
        ret_qty[r["item_id"]] = ret_qty.get(r["item_id"], 0) \
            + r["returned_qty"]
        ret_val[r["item_id"]] = ret_val.get(r["item_id"], 0) \
            + r["refund_excl_tax_pkr"]
    for item_id, qty in ret_qty.items():
        i = items[item_id]
        if qty > i["qty"]:
            bad(f"returns: returned qty {qty} exceeds sold qty "
                f"{i['qty']} on {item_id}")
        if ret_val[item_id] > i["qty"] * i["unit_price_pkr"] \
                - i["discount_pkr"]:
            bad(f"returns: refund value exceeds net line value "
                f"on {item_id}")


def dedupe_identical(table, rows):
    key = KEYS.get(table)
    if key is None:
        return rows, 0
    seen, kept, absorbed = {}, [], 0
    for row in rows:
        if row[key] in seen:
            if seen[row[key]] == row:
                absorbed += 1
                continue
            fail(f"{table}: conflicting duplicate rows for "
                 f"{key}={row[key]} with no ingestion timestamp to "
                 "govern which wins -- agree the rule before building")
        seen[row[key]] = row
        kept.append(row)
    return kept, absorbed


def main():
    data = {table: load(table) for table in SPEC}
    for table in SPEC:
        data[table], absorbed = dedupe_identical(table, data[table])
        if absorbed:
            print(f"{table}: absorbed {absorbed} identical "
                  "re-landed row(s)")
    validate(data)
    DB.parent.mkdir(parents=True, exist_ok=True)
    tmp = DB.with_suffix(".db.tmp")
    if tmp.exists():
        tmp.unlink()
    con = sqlite3.connect(tmp)
    try:
        con.executescript((ROOT / "data" / "schema.sql")
                          .read_text(encoding="utf-8"))
        for table, (cols, *_rest) in SPEC.items():
            con.executemany(
                f"INSERT INTO {table} ({','.join(cols)}) "
                f"VALUES ({','.join('?' * len(cols))})",
                [[row[c] for c in cols] for row in data[table]])
            print(f"loaded {table}: {len(data[table])} raw rows")
        for sql_file in sorted((ROOT / "semantic").glob("*.sql")):
            con.executescript(sql_file.read_text(encoding="utf-8"))
            print(f"applied semantic/{sql_file.name}")
        con.commit()
        views = [r[0] for r in con.execute(
            "SELECT name FROM sqlite_master WHERE type='view' "
            "ORDER BY name")]
    except Exception:
        con.close()
        tmp.unlink(missing_ok=True)
        raise
    con.close()
    tmp.replace(DB)
    print(f"views live: {views}")


if __name__ == "__main__":
    main()
