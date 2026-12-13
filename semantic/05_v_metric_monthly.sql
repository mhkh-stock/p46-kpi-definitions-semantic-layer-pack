-- Semantic layer 05: governed metrics by order month (PKT).
-- Accrual metrics (revenue, margin, orders) are recognised in the
-- order month; collected_cash_pkr is the one cash-basis column and is
-- recognised in the payment month -- the catalogue says so explicitly
-- so the two are never compared as if they were the same thing.
-- The month list is the union of order months (PKT), cash months and
-- old-Report-A months (UTC): a month that appears in any report gets
-- a row (zeros where a basis has nothing), so monthly columns always
-- sum to the period totals instead of silently dropping a month
-- that only one definition can see.
CREATE VIEW v_metric_monthly AS
WITH months AS (
    SELECT order_month_pkt AS month FROM v_order_money
    UNION
    SELECT paid_month_pkt FROM v_payments_deduped
    WHERE paid_at_pkt <= '2026-11-30 23:59:59'
    UNION
    SELECT substr(ordered_at_utc, 1, 7) FROM orders
)
SELECT months.month,
       COALESCE(m.gross_revenue_pkr, 0)  AS gross_revenue_pkr,
       COALESCE(m.discounts_pkr, 0)      AS discounts_pkr,
       COALESCE(m.net_revenue_pkr, 0)    AS net_revenue_pkr,
       COALESCE(m.tax_net_pkr, 0)        AS tax_net_pkr,
       COALESCE(m.delivery_fees_pkr, 0)  AS delivery_fees_pkr,
       COALESCE(m.invoiced_total_pkr, 0) AS invoiced_total_pkr,
       COALESCE(m.orders_completed, 0)   AS orders_completed,
       COALESCE(m.units_sold_net, 0)     AS units_sold_net,
       COALESCE(m.gross_margin_pkr, 0)   AS gross_margin_pkr,
       COALESCE(m.returned_value_pkr, 0) AS returned_value_pkr,
       COALESCE(m.orders_cancelled, 0)   AS orders_cancelled,
       COALESCE(m.orders_total, 0)       AS orders_total,
       COALESCE(c.collected_cash_pkr, 0) AS collected_cash_pkr
FROM months
LEFT JOIN (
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
) m ON m.month = months.month
LEFT JOIN (
    SELECT paid_month_pkt AS month, SUM(signed_amount_pkr) AS collected_cash_pkr
    FROM v_payments_deduped
    WHERE paid_at_pkt <= '2026-11-30 23:59:59'
    GROUP BY paid_month_pkt
) c ON c.month = months.month;
