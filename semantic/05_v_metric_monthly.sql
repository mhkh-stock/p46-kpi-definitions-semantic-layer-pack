-- Semantic layer 05: governed metrics by order month (PKT).
-- Accrual metrics (revenue, margin, orders) are recognised in the
-- order month; collected_cash_pkr is the one cash-basis column and is
-- recognised in the payment month -- the catalogue says so explicitly
-- so the two are never compared as if they were the same thing.
CREATE VIEW v_metric_monthly AS
SELECT m.month,
       m.gross_revenue_pkr, m.discounts_pkr, m.net_revenue_pkr,
       m.tax_net_pkr, m.delivery_fees_pkr, m.invoiced_total_pkr,
       m.orders_completed, m.units_sold_net, m.gross_margin_pkr,
       m.returned_value_pkr, m.orders_cancelled, m.orders_total,
       COALESCE(c.collected_cash_pkr, 0) AS collected_cash_pkr
FROM (
    SELECT order_month_pkt AS month,
           SUM(CASE WHEN status = 'completed' THEN gross_pkr ELSE 0 END)
               AS gross_revenue_pkr,
           SUM(CASE WHEN status = 'completed' THEN discount_pkr ELSE 0 END)
               AS discounts_pkr,
           SUM(CASE WHEN status = 'completed' THEN net_revenue_pkr ELSE 0 END)
               AS net_revenue_pkr,
           SUM(CASE WHEN status = 'completed' THEN tax_net_pkr ELSE 0 END)
               AS tax_net_pkr,
           SUM(CASE WHEN status = 'completed' THEN delivery_fee_pkr ELSE 0 END)
               AS delivery_fees_pkr,
           SUM(CASE WHEN status = 'completed' THEN invoiced_total_pkr ELSE 0 END)
               AS invoiced_total_pkr,
           SUM(status = 'completed') AS orders_completed,
           SUM(CASE WHEN status = 'completed'
                    THEN qty - returned_qty ELSE 0 END) AS units_sold_net,
           SUM(CASE WHEN status = 'completed'
                    THEN net_revenue_pkr - cogs_net_pkr ELSE 0 END)
               AS gross_margin_pkr,
           SUM(CASE WHEN status IN ('completed', 'returned')
                    THEN returned_excl_tax_pkr ELSE 0 END) AS returned_value_pkr,
           SUM(status = 'cancelled') AS orders_cancelled,
           COUNT(*) AS orders_total
    FROM v_order_money GROUP BY order_month_pkt
) m
LEFT JOIN (
    SELECT paid_month_pkt AS month, SUM(signed_amount_pkr) AS collected_cash_pkr
    FROM v_payments_deduped
    WHERE paid_at_pkt <= '2026-11-30 23:59:59'
    GROUP BY paid_month_pkt
) c ON c.month = m.month;
