-- Semantic layer 06: the two OLD reports, rebuilt exactly as each
-- team used to compute them, so the disagreement can be measured.
-- Report A (Sales): raw order_items joined to raw orders -- no
--   deduplication, every status, list price + tax, month by UTC.
-- Report B (Finance): net cash (payments - refunds, deduplicated by
--   payment_id), month by payment date, cut off at 2026-11-30.
-- Neither is "wrong arithmetic"; both are ungoverned definitions.
CREATE VIEW v_report_a_old_monthly AS
SELECT substr(o.ordered_at_utc, 1, 7) AS month,
       SUM(i.qty * i.unit_price_pkr + i.tax_pkr) AS report_a_revenue_pkr,
       COUNT(DISTINCT o.order_id) AS orders_seen
FROM orders o
JOIN order_items i ON i.order_id = o.order_id
GROUP BY substr(o.ordered_at_utc, 1, 7);

CREATE VIEW v_report_b_old_monthly AS
SELECT paid_month_pkt AS month,
       SUM(signed_amount_pkr) AS report_b_revenue_pkr,
       COUNT(*) AS cash_rows
FROM v_payments_deduped
WHERE paid_at_pkt <= '2026-11-30 23:59:59'
GROUP BY paid_month_pkt;

-- Both reports rebuilt on the governed metric: one number, by the
-- order month in PKT. This is the view both teams now read.
CREATE VIEW v_reports_governed_monthly AS
SELECT month, net_revenue_pkr AS governed_net_revenue_pkr,
       gross_revenue_pkr, orders_completed
FROM v_metric_monthly;
