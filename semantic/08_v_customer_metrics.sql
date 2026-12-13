-- Semantic layer 08: governed customer metrics (completed orders).
CREATE VIEW v_customer_metrics AS
SELECT c.customer_id, c.customer_name, c.segment, c.city,
       COUNT(m.order_id) AS orders_completed,
       COALESCE(SUM(m.net_revenue_pkr), 0) AS net_revenue_pkr,
       COALESCE(SUM(m.invoiced_total_pkr - m.cash_at_cutoff_pkr
                    - m.cash_after_cutoff_pkr), 0) AS outstanding_pkr,
       MIN(m.order_month_pkt) AS first_order_month,
       MAX(m.order_month_pkt) AS last_order_month
FROM customers c
LEFT JOIN v_order_money m
       ON m.customer_id = c.customer_id AND m.status = 'completed'
GROUP BY c.customer_id, c.customer_name, c.segment, c.city;
