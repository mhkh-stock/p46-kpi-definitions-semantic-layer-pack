#!/usr/bin/env python3
"""Generate the SAMPLE source data for P46 (seed 46, deterministic).

Neelum General Wholesale, Muzaffarabad is a FICTIONAL business. Every
row written here is synthetic SAMPLE data, generated to plant the
definitional traps that make two honest "revenue" reports disagree:

  * cancelled / pending / fully-returned orders mixed into the orders
    table next to completed ones;
  * line discounts and category tax (0% / 5% / 18%) so gross, net and
    tax-inclusive totals are three different numbers;
  * partial returns with their own refund amounts;
  * partial payments, unpaid orders, advances on pending orders,
    prepayments on cancelled orders not yet refunded, refunds still
    pending on returned orders, and cash that lands after the
    2026-11-30 reporting cut-off;
  * duplicate order rows and duplicate payment rows re-landed with a
    later ingested_at (same business key, same amounts);
  * orders placed just after midnight PKT on the 1st of a month, whose
    UTC timestamp still belongs to the previous month.

Money is whole PKR (integers) so every reconciliation is exact.

Run: python3 src/generate_data.py   (NOT run on a real client)
Outputs: data/raw/*_SAMPLE.csv + data/raw/data_manifest.json
"""
import csv
import json
import random
from datetime import date, datetime, time, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
SEED = 46
PERIOD_START = date(2025, 12, 1)
PERIOD_END = date(2026, 11, 30)          # reporting cut-off (PKT)
MONTHS = [(2025, 12)] + [(2026, m) for m in range(1, 12)]
# orders per month: gentle growth + seasonal shape (SAMPLE)
MONTH_ORDERS = [252, 238, 246, 288, 302, 274, 318, 296, 284, 322, 348, 372]
assert len(MONTH_ORDERS) == 12

CITIES = ["Muzaffarabad", "Bagh", "Rawalakot", "Kotli", "Mirpur",
          "Abbottabad", "Mansehra", "Islamabad"]
# category -> (tax_rate, [(product, list_price_pkr), ...])
CATALOGUE = {
    "Kitchen": (0.18, [("Steel dinner set 24pc", 4850), ("Non-stick karahi 30cm", 2650),
                       ("Electric kettle 1.8L", 3290), ("Pressure cooker 7L", 5400),
                       ("Glass jug set 7pc", 1450), ("Cutlery set 24pc", 1980),
                       ("Frying pan 28cm", 1725), ("Tea flask 1L", 1150),
                       ("Storage jars 12pc", 1290), ("Chopping board set", 640)]),
    "Home Care": (0.18, [("Detergent powder 3kg", 1180), ("Dishwash liquid 1L", 340),
                         ("Floor cleaner 1.5L", 460), ("Bleach 1L", 210),
                         ("Scrub pads 12pc", 180), ("Garbage bags 30pc", 390),
                         ("Air freshener 300ml", 520), ("Mop with bucket", 1890),
                         ("Laundry soap 6pc", 420), ("Toilet cleaner 750ml", 310)]),
    "Personal Care": (0.18, [("Shampoo 650ml", 890), ("Bath soap 4pc", 360),
                             ("Toothpaste 200g", 295), ("Hand wash 500ml", 330),
                             ("Hair oil 200ml", 450), ("Body lotion 400ml", 620),
                             ("Face wash 150ml", 540), ("Tissue box 5pc", 475),
                             ("Cotton buds 200pc", 160), ("Shaving foam 250ml", 580)]),
    "Pantry": (0.05, [("Basmati rice 10kg", 3850), ("Cooking oil 5L", 2760),
                      ("Sugar 5kg", 820), ("Tea leaves 950g", 1640),
                      ("Red lentils 2kg", 690), ("Chickpeas 2kg", 780),
                      ("Wheat flour 10kg", 1420), ("Salt 800g 6pc", 240),
                      ("Spice box assorted", 960), ("Dates 1kg", 1100)]),
    "Electrical": (0.18, [("LED bulb 12W 4pc", 720), ("Extension board 4-way", 980),
                          ("Rechargeable fan", 6850), ("Iron 1200W", 3450),
                          ("Hair dryer 1800W", 2980), ("Power bank 10000mAh", 2650),
                          ("USB charger 25W", 850), ("Table lamp", 1540),
                          ("Electric heater 2-bar", 5200), ("Torch rechargeable", 690)]),
    "Stationery": (0.0, [("Notebook A4 6pc", 780), ("Ball pens 50pc", 650),
                         ("Geometry box", 420), ("A4 paper ream", 1150),
                         ("File folders 12pc", 540), ("Glue sticks 12pc", 360),
                         ("Markers 12pc", 480), ("Stapler with pins", 590),
                         ("Calculator 12-digit", 1320), ("Envelopes 100pc", 450)]),
}
FIRST = ["Ahmed", "Fatima", "Bilal", "Ayesha", "Usman", "Maryam", "Hassan",
         "Zainab", "Ali", "Hira", "Omar", "Noor", "Yusuf", "Iqra", "Hamza",
         "Sana", "Talha", "Amna", "Shahid", "Rabia"]
LAST = ["Khan", "Malik", "Qureshi", "Sheikh", "Butt", "Chaudhry", "Mir",
        "Dar", "Bhatti", "Raja", "Abbasi", "Satti", "Mughal", "Ansari"]


def month_days(y, m):
    first = date(y, m, 1)
    nxt = date(y + (m == 12), m % 12 + 1, 1)
    return (nxt - first).days


def main():
    rng = random.Random(SEED)
    RAW.mkdir(parents=True, exist_ok=True)

    # ---- customers (SAMPLE) -------------------------------------------
    customers = []
    for i in range(1, 651):
        segment = "wholesale" if rng.random() < 0.38 else "retail"
        customers.append({
            "customer_id": f"C{i:04d}",
            "customer_name": f"{rng.choice(FIRST)} {rng.choice(LAST)} (SAMPLE)",
            "segment": segment,
            "city": rng.choice(CITIES),
            "joined_date": (PERIOD_START - timedelta(days=rng.randint(0, 700))).isoformat(),
        })
    cust_weight = [(3.2 if c["segment"] == "wholesale" else 1.0)
                   * (0.15 + rng.random() ** 3 * 6) for c in customers]

    # ---- products (SAMPLE) --------------------------------------------
    products = []
    pid = 0
    for category, (tax_rate, items) in CATALOGUE.items():
        for name, price in items:
            pid += 1
            products.append({
                "product_id": f"P{pid:03d}", "product_name": name,
                "category": category, "list_price_pkr": price,
                "cost_pkr": round(price * rng.uniform(0.55, 0.80)),
                "tax_rate": tax_rate,
            })

    # ---- orders / items / returns / payments (SAMPLE) -----------------
    orders, items, returns, payments = [], [], [], []
    oid = iid = rid = payid = 0
    traps = {"cancelled": 0, "pending": 0, "returned_full": 0,
             "partial_return_orders": 0, "month_boundary_orders": 0,
             "partial_paid": 0, "unpaid_completed": 0,
             "cash_after_cutoff_orders": 0}

    def add_payment(order_id, when, amount, kind):
        nonlocal payid
        if amount <= 0:
            return
        payid += 1
        payments.append({
            "payment_id": f"PAY{payid:06d}", "order_id": order_id,
            "paid_at_pkt": when.strftime("%Y-%m-%d %H:%M:%S"),
            "amount_pkr": int(amount), "kind": kind,
            "method": rng.choice(["cash", "bank_transfer", "card", "mobile_wallet"]),
            "ingested_at": (when + timedelta(hours=rng.randint(1, 30))).strftime("%Y-%m-%d %H:%M:%S"),
        })

    for (y, m), n_orders in zip(MONTHS, MONTH_ORDERS):
        for _ in range(n_orders):
            oid += 1
            order_id = f"ORD{oid:06d}"
            cust = rng.choices(customers, weights=cust_weight)[0]
            # ~1.2% planted month-boundary orders: 00:10-04:50 PKT on the
            # 1st, so the UTC timestamp is still the previous month.
            if rng.random() < 0.012 and (y, m) != (2025, 12):
                placed = datetime.combine(date(y, m, 1),
                                          time(rng.randint(0, 4), rng.randint(10, 50)))
                traps["month_boundary_orders"] += 1
            else:
                placed = datetime.combine(
                    date(y, m, rng.randint(1, month_days(y, m))),
                    time(rng.randint(8, 21), rng.randint(0, 59)))
            roll = rng.random()
            if roll < 0.045:
                status = "cancelled"
            elif roll < 0.065:
                status = "pending"
            elif roll < 0.085:
                status = "returned"
            else:
                status = "completed"
            traps[{"cancelled": "cancelled", "pending": "pending",
                   "returned": "returned_full"}.get(status, "x")] = \
                traps.get({"cancelled": "cancelled", "pending": "pending",
                           "returned": "returned_full"}.get(status, "x"), 0) + (status != "completed")
            channel = rng.choices(["counter", "phone", "whatsapp", "online"],
                                  weights=[45, 20, 25, 10])[0]
            delivery = 0 if channel == "counter" else rng.choice([150, 200, 250, 300])
            orders.append({
                "order_id": order_id, "customer_id": cust["customer_id"],
                "ordered_at_pkt": placed.strftime("%Y-%m-%d %H:%M:%S"),
                "ordered_at_utc": (placed - timedelta(hours=5)).strftime("%Y-%m-%d %H:%M:%S"),
                "status": status, "channel": channel,
                "delivery_fee_pkr": delivery,
                "ingested_at": (placed + timedelta(hours=rng.randint(1, 48))).strftime("%Y-%m-%d %H:%M:%S"),
            })

            n_lines = rng.choices([1, 2, 3, 4, 5], weights=[18, 30, 28, 16, 8])[0]
            chosen = rng.sample(products, n_lines)
            disc_cap = 0.22 if cust["segment"] == "wholesale" else 0.12
            line_rows = []
            for prod in chosen:
                iid += 1
                qty = rng.randint(2, 24) if cust["segment"] == "wholesale" else rng.randint(1, 5)
                gross = qty * prod["list_price_pkr"]
                discount = round(gross * rng.choice([0, 0, 0.03, 0.05, 0.08, 0.10, disc_cap]))
                tax = round((gross - discount) * prod["tax_rate"])
                row = {"item_id": f"ITM{iid:07d}", "order_id": order_id,
                       "product_id": prod["product_id"], "qty": qty,
                       "unit_price_pkr": prod["list_price_pkr"],
                       "discount_pkr": discount, "tax_pkr": tax}
                items.append(row)
                line_rows.append((row, prod))

            gross = sum(r["qty"] * r["unit_price_pkr"] for r, _ in line_rows)
            discount = sum(r["discount_pkr"] for r, _ in line_rows)
            tax = sum(r["tax_pkr"] for r, _ in line_rows)
            pre_return_total = gross - discount + tax + delivery

            # ---- returns ------------------------------------------------
            return_total = 0
            if status == "returned":
                for row, _ in line_rows:
                    rid += 1
                    excl = row["qty"] * row["unit_price_pkr"] - row["discount_pkr"]
                    returns.append({
                        "return_id": f"RET{rid:06d}", "item_id": row["item_id"],
                        "order_id": order_id, "returned_qty": row["qty"],
                        "refund_excl_tax_pkr": excl,
                        "refund_tax_pkr": row["tax_pkr"],
                        "returned_at_pkt": (placed + timedelta(days=rng.randint(2, 9))).strftime("%Y-%m-%d %H:%M:%S"),
                    })
                    return_total += excl + row["tax_pkr"]
            elif status == "completed" and rng.random() < 0.07:
                traps["partial_return_orders"] += 1
                for row, _ in rng.sample(line_rows, rng.randint(1, len(line_rows))):
                    ret_qty = rng.randint(1, row["qty"])
                    excl = round((row["qty"] * row["unit_price_pkr"] - row["discount_pkr"])
                                 * ret_qty / row["qty"])
                    rtax = round(row["tax_pkr"] * ret_qty / row["qty"])
                    rid += 1
                    returns.append({
                        "return_id": f"RET{rid:06d}", "item_id": row["item_id"],
                        "order_id": order_id, "returned_qty": ret_qty,
                        "refund_excl_tax_pkr": excl, "refund_tax_pkr": rtax,
                        "returned_at_pkt": (placed + timedelta(days=rng.randint(2, 12))).strftime("%Y-%m-%d %H:%M:%S"),
                    })
                    return_total += excl + rtax

            # ---- payments ------------------------------------------------
            pay_when = placed + timedelta(days=rng.randint(0, 14),
                                          hours=rng.randint(0, 10))
            if status == "completed":
                roll = rng.random()
                if roll < 0.76:                       # paid in full
                    add_payment(order_id, pay_when, pre_return_total, "payment")
                    paid = pre_return_total
                elif roll < 0.88:                     # partial (2 instalments)
                    traps["partial_paid"] += 1
                    first = round(pre_return_total * rng.uniform(0.35, 0.6))
                    second = round(pre_return_total * rng.uniform(0.15, 0.35))
                    add_payment(order_id, pay_when, first, "payment")
                    add_payment(order_id, pay_when + timedelta(days=rng.randint(7, 30)),
                                second, "payment")
                    paid = first + second
                elif roll < 0.94:                     # unpaid at cut-off
                    traps["unpaid_completed"] += 1
                    paid = 0
                else:                                 # paid, but slowly
                    add_payment(order_id, placed + timedelta(days=rng.randint(25, 55)),
                                pre_return_total, "payment")
                    paid = pre_return_total
                if return_total:
                    refund = min(return_total, paid)
                    add_payment(order_id, placed + timedelta(days=rng.randint(4, 16)),
                                refund, "refund")
            elif status == "cancelled":
                if rng.random() < 0.35:               # prepaid, maybe refunded
                    prepaid = round(pre_return_total * rng.choice([0.5, 1.0]))
                    add_payment(order_id, pay_when, prepaid, "payment")
                    if rng.random() < 0.80:
                        add_payment(order_id, pay_when + timedelta(days=rng.randint(2, 10)),
                                    prepaid, "refund")
            elif status == "pending":
                if rng.random() < 0.40:               # advance held
                    add_payment(order_id, pay_when,
                                round(pre_return_total * rng.uniform(0.3, 0.5)), "payment")
            elif status == "returned":
                add_payment(order_id, pay_when, pre_return_total, "payment")
                if rng.random() < 0.85:               # refunded; else still held
                    add_payment(order_id, placed + timedelta(days=rng.randint(5, 18)),
                                return_total, "refund")

    # ---- planted duplicate rows (re-landed, later ingested_at) ----------
    dup_orders = rng.sample(orders, 45)
    for row in dup_orders:
        clone = dict(row)
        clone["ingested_at"] = (datetime.strptime(row["ingested_at"], "%Y-%m-%d %H:%M:%S")
                                + timedelta(days=rng.randint(1, 6))).strftime("%Y-%m-%d %H:%M:%S")
        orders.append(clone)
    dup_payments = rng.sample(payments, 28)
    for row in dup_payments:
        clone = dict(row)
        clone["ingested_at"] = (datetime.strptime(row["ingested_at"], "%Y-%m-%d %H:%M:%S")
                                + timedelta(days=rng.randint(1, 6))).strftime("%Y-%m-%d %H:%M:%S")
        payments.append(clone)

    traps.pop("x", None)
    cutoff = datetime.combine(PERIOD_END, time(23, 59, 59))
    traps["cash_after_cutoff_orders"] = len({
        p["order_id"] for p in payments
        if datetime.strptime(p["paid_at_pkt"], "%Y-%m-%d %H:%M:%S") > cutoff})
    traps["duplicate_order_rows"] = len(dup_orders)
    traps["duplicate_payment_rows"] = len(dup_payments)

    files = {"customers_SAMPLE.csv": customers, "products_SAMPLE.csv": products,
             "orders_SAMPLE.csv": orders, "order_items_SAMPLE.csv": items,
             "returns_SAMPLE.csv": returns, "payments_SAMPLE.csv": payments}
    for name, rows in files.items():
        with open(RAW / name, "w", newline="", encoding="utf-8") as fh:
            writer = csv.DictWriter(fh, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
    manifest = {
        "sample": True, "business": "Neelum General Wholesale, Muzaffarabad (FICTIONAL)",
        "seed": SEED, "period_pkt": [str(PERIOD_START), str(PERIOD_END)],
        "row_counts_raw": {name: len(rows) for name, rows in files.items()},
        "planted_traps": traps,
        "note": "All rows are synthetic SAMPLE data. Money is whole PKR. "
                "Duplicate rows share the business key with a later ingested_at.",
    }
    (RAW / "data_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n",
                                            encoding="utf-8")
    print(f"SAMPLE data written: {manifest['row_counts_raw']}")
    print(f"planted traps: {traps}")


if __name__ == "__main__":
    main()
