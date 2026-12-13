-- Semantic layer 01: one row per order.
-- The raw feed re-lands duplicate order rows; the governed rule is
-- "latest ingested_at wins per order_id" (a same-second correction
-- landed later in the file wins the tie). Every metric reads orders
-- through this view, never from the raw table.
CREATE VIEW v_orders_deduped AS
SELECT order_id, customer_id, ordered_at_pkt, ordered_at_utc, status,
       channel, delivery_fee_pkr,
       substr(ordered_at_pkt, 1, 7) AS order_month_pkt,
       substr(ordered_at_utc, 1, 7) AS order_month_utc
FROM (
    SELECT *, ROW_NUMBER() OVER (
        PARTITION BY order_id ORDER BY ingested_at DESC, rowid DESC) AS rn
    FROM orders
)
WHERE rn = 1;
