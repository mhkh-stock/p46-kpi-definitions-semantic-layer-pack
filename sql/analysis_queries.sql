-- P46 analysis queries: every query reads the semantic views.
-- 1. The governed revenue number both reports now use
SELECT SUM(net_revenue_pkr) AS net_revenue_pkr
FROM v_order_money WHERE status = 'completed';
-- 2. The two old reports, period totals
SELECT (SELECT SUM(report_a_revenue_pkr) FROM v_report_a_old_monthly) AS report_a_old,
       (SELECT SUM(report_b_revenue_pkr) FROM v_report_b_old_monthly) AS report_b_old;
-- 3. The bridge, step by step
SELECT step, component, amount_pkr, kind FROM v_reconciliation_bridge ORDER BY step;
-- 4. Governed monthly KPIs with AOV and margin %
SELECT month, net_revenue_pkr, orders_completed,
       ROUND(1.0 * net_revenue_pkr / NULLIF(orders_completed, 0)) AS aov_net_pkr,
       ROUND(100.0 * gross_margin_pkr / NULLIF(net_revenue_pkr, 0), 2) AS margin_pct
FROM v_metric_monthly ORDER BY month;
-- 5. Discount rate and cancellation rate by month
SELECT month, ROUND(100.0 * discounts_pkr / NULLIF(gross_revenue_pkr, 0), 2) AS discount_rate_pct,
       ROUND(100.0 * orders_cancelled / NULLIF(orders_total, 0), 2) AS cancellation_rate_pct
FROM v_metric_monthly ORDER BY month;
-- 6. Category net revenue and margin
SELECT category, SUM(net_revenue_pkr) AS net_revenue_pkr,
       SUM(gross_margin_pkr) AS gross_margin_pkr
FROM v_product_metrics GROUP BY category ORDER BY net_revenue_pkr DESC;
-- 7. Top 10 customers by governed net revenue, with what they still owe
SELECT customer_id, segment, city, orders_completed, net_revenue_pkr, outstanding_pkr
FROM v_customer_metrics ORDER BY net_revenue_pkr DESC LIMIT 10;
-- 8. Cash held on orders that are not sales (the Finance trap)
SELECT status, COUNT(*) AS orders, SUM(cash_at_cutoff_pkr) AS cash_held_pkr
FROM v_order_money WHERE status <> 'completed' GROUP BY status;
-- 9. Month-boundary orders (UTC month <> PKT month)
SELECT COUNT(*) AS orders, SUM(gross_pkr + tax_pkr) AS value_pkr
FROM v_order_money WHERE order_month_pkt <> order_month_utc;
-- 10. Collection rate on completed orders
SELECT ROUND(100.0 * SUM(cash_at_cutoff_pkr) / NULLIF(SUM(invoiced_total_pkr), 0), 2)
       AS collection_rate_pct
FROM v_order_money WHERE status = 'completed';
