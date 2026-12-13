-- Semantic layer 04: one row per order with every money component.
-- This is the single place order money is defined; all 19 governed
-- metrics and the reconciliation bridge read from here.
-- Reporting cut-off: 2026-11-30 (PKT). Cash after the cut-off is kept
-- in its own column, never silently dropped or silently included.
CREATE VIEW v_order_money AS
SELECT o.order_id, o.customer_id, o.status, o.channel,
       o.order_month_pkt, o.order_month_utc, o.delivery_fee_pkr,
       COALESCE(l.gross_pkr, 0)            AS gross_pkr,
       COALESCE(l.discount_pkr, 0)         AS discount_pkr,
       COALESCE(l.tax_pkr, 0)              AS tax_pkr,
       COALESCE(l.returned_excl_tax_pkr, 0) AS returned_excl_tax_pkr,
       COALESCE(l.returned_tax_pkr, 0)     AS returned_tax_pkr,
       COALESCE(l.qty, 0)                  AS qty,
       COALESCE(l.returned_qty, 0)         AS returned_qty,
       COALESCE(l.cogs_net_pkr, 0)         AS cogs_net_pkr,
       COALESCE(l.gross_pkr, 0) - COALESCE(l.discount_pkr, 0)
           - COALESCE(l.returned_excl_tax_pkr, 0) AS net_revenue_pkr,
       COALESCE(l.tax_pkr, 0) - COALESCE(l.returned_tax_pkr, 0)
           AS tax_net_pkr,
       COALESCE(l.gross_pkr, 0) - COALESCE(l.discount_pkr, 0)
           - COALESCE(l.returned_excl_tax_pkr, 0)
           + COALESCE(l.tax_pkr, 0) - COALESCE(l.returned_tax_pkr, 0)
           + o.delivery_fee_pkr            AS invoiced_total_pkr,
       COALESCE(c.cash_at_cutoff_pkr, 0)   AS cash_at_cutoff_pkr,
       COALESCE(c.cash_after_cutoff_pkr, 0) AS cash_after_cutoff_pkr,
       COALESCE(c.refunds_at_cutoff_pkr, 0) AS refunds_at_cutoff_pkr
FROM v_orders_deduped o
LEFT JOIN (
    SELECT order_id, SUM(gross_pkr) AS gross_pkr,
           SUM(discount_pkr) AS discount_pkr, SUM(tax_pkr) AS tax_pkr,
           SUM(returned_excl_tax_pkr) AS returned_excl_tax_pkr,
           SUM(returned_tax_pkr) AS returned_tax_pkr,
           SUM(qty) AS qty, SUM(returned_qty) AS returned_qty,
           SUM(cogs_net_pkr) AS cogs_net_pkr
    FROM v_order_lines GROUP BY order_id
) l ON l.order_id = o.order_id
LEFT JOIN (
    SELECT order_id,
           SUM(CASE WHEN paid_at_pkt <= '2026-11-30 23:59:59'
                    THEN signed_amount_pkr ELSE 0 END) AS cash_at_cutoff_pkr,
           SUM(CASE WHEN paid_at_pkt > '2026-11-30 23:59:59'
                    THEN signed_amount_pkr ELSE 0 END) AS cash_after_cutoff_pkr,
           SUM(CASE WHEN kind = 'refund'
                     AND paid_at_pkt <= '2026-11-30 23:59:59'
                    THEN amount_pkr ELSE 0 END) AS refunds_at_cutoff_pkr
    FROM v_payments_deduped GROUP BY order_id
) c ON c.order_id = o.order_id;
