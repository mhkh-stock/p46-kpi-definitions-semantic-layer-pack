#!/usr/bin/env python3
"""Build the P46 SQLite database: schema -> raw CSVs -> semantic views.

The .db is a local build artefact (rebuildable, gitignored, never
uploaded). The semantic views in semantic/*.sql are applied in
filename order and are the single source of truth for every metric.

Run: python3 src/build_db.py
Output: data/processed/semantic.db
"""
import csv
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "data" / "processed" / "semantic.db"
TABLES = ["customers", "products", "orders", "order_items", "returns",
          "payments"]


def main():
    DB.parent.mkdir(parents=True, exist_ok=True)
    if DB.exists():
        DB.unlink()
    con = sqlite3.connect(DB)
    con.executescript((ROOT / "data" / "schema.sql").read_text(encoding="utf-8"))
    for table in TABLES:
        path = ROOT / "data" / "raw" / f"{table}_SAMPLE.csv"
        with open(path, newline="", encoding="utf-8") as fh:
            rows = list(csv.DictReader(fh))
        cols = list(rows[0])
        con.executemany(
            f"INSERT INTO {table} ({','.join(cols)}) "
            f"VALUES ({','.join('?' * len(cols))})",
            [[row[c] for c in cols] for row in rows])
        print(f"loaded {table}: {len(rows)} raw rows")
    for sql_file in sorted((ROOT / "semantic").glob("*.sql")):
        con.executescript(sql_file.read_text(encoding="utf-8"))
        print(f"applied semantic/{sql_file.name}")
    con.commit()
    views = [r[0] for r in con.execute(
        "SELECT name FROM sqlite_master WHERE type='view' ORDER BY name")]
    print(f"views live: {views}")
    con.close()


if __name__ == "__main__":
    main()
