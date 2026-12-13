-- P46 raw source DDL, exactly as landed (SAMPLE data).
-- No primary keys on orders/payments: the raw feed re-lands duplicate
-- rows, and the semantic layer (semantic/01, semantic/02) is where
-- deduplication is defined once. Money is whole PKR (integers).

CREATE TABLE customers (
    customer_id   TEXT,
    customer_name TEXT,
    segment       TEXT,          -- retail | wholesale
    city          TEXT,
    joined_date   TEXT           -- YYYY-MM-DD
);

CREATE TABLE products (
    product_id     TEXT,
    product_name   TEXT,
    category       TEXT,
    list_price_pkr INTEGER,      -- excl. tax
    cost_pkr       INTEGER,      -- unit cost, excl. tax
    tax_rate       REAL          -- 0.00 | 0.05 | 0.18
);

CREATE TABLE orders (
    order_id         TEXT,       -- business key (duplicates exist raw)
    customer_id      TEXT,
    ordered_at_pkt   TEXT,       -- business timezone, YYYY-MM-DD HH:MM:SS
    ordered_at_utc   TEXT,       -- same instant in UTC (the old Report A used this)
    status           TEXT,       -- completed | cancelled | pending | returned
    channel          TEXT,       -- counter | phone | whatsapp | online
    delivery_fee_pkr INTEGER,
    ingested_at      TEXT        -- when this copy of the row landed
);

CREATE TABLE order_items (
    item_id        TEXT,
    order_id       TEXT,
    product_id     TEXT,
    qty            INTEGER,
    unit_price_pkr INTEGER,      -- list price at order time, excl. tax
    discount_pkr   INTEGER,      -- line discount, excl. tax
    tax_pkr        INTEGER       -- tax on (gross - discount)
);

CREATE TABLE returns (
    return_id           TEXT,
    item_id             TEXT,
    order_id            TEXT,
    returned_qty        INTEGER,
    refund_excl_tax_pkr INTEGER, -- value returned, net of discount, excl. tax
    refund_tax_pkr      INTEGER,
    returned_at_pkt     TEXT
);

CREATE TABLE payments (
    payment_id  TEXT,            -- business key (duplicates exist raw)
    order_id    TEXT,
    paid_at_pkt TEXT,
    amount_pkr  INTEGER,         -- always positive; direction is `kind`
    kind        TEXT,            -- payment | refund
    method      TEXT,            -- cash | bank_transfer | card | mobile_wallet
    ingested_at TEXT
);
