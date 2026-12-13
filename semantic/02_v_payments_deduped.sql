-- Semantic layer 02: one row per payment/refund.
-- Same governed rule as orders: latest ingested_at wins per
-- payment_id. signed_amount_pkr is + for a payment, - for a refund,
-- so net cash is always a plain SUM.
CREATE VIEW v_payments_deduped AS
SELECT payment_id, order_id, paid_at_pkt, amount_pkr, kind, method,
       CASE WHEN kind = 'refund' THEN -amount_pkr ELSE amount_pkr END
           AS signed_amount_pkr,
       substr(paid_at_pkt, 1, 7) AS paid_month_pkt
FROM (
    SELECT *, ROW_NUMBER() OVER (
        PARTITION BY payment_id ORDER BY ingested_at DESC, rowid DESC) AS rn
    FROM payments
)
WHERE rn = 1;
