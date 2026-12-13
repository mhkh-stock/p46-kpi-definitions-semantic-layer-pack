-- Semantic layer 07: the bridge from Report A to Report B.
-- Every step is one named definitional difference, computed from
-- v_order_money (plus the raw Report A total for step 1). The steps
-- sum exactly to Report B; there is no "other / rounding" line.
CREATE VIEW v_reconciliation_bridge AS
SELECT 1 AS step, 'Report A (Sales, old definition)' AS component,
       (SELECT SUM(report_a_revenue_pkr) FROM v_report_a_old_monthly)
           AS amount_pkr, 'start' AS kind
UNION ALL SELECT 2, 'Duplicate order rows counted twice',
       -((SELECT SUM(report_a_revenue_pkr) FROM v_report_a_old_monthly)
         - (SELECT SUM(gross_pkr + tax_pkr) FROM v_order_money)), 'adjust'
UNION ALL SELECT 3, 'Cancelled orders included by Sales',
       -(SELECT SUM(gross_pkr + tax_pkr) FROM v_order_money
         WHERE status = 'cancelled'), 'adjust'
UNION ALL SELECT 4, 'Fully returned orders included by Sales',
       -(SELECT SUM(gross_pkr + tax_pkr) FROM v_order_money
         WHERE status = 'returned'), 'adjust'
UNION ALL SELECT 5, 'Pending (unfulfilled) orders included by Sales',
       -(SELECT SUM(gross_pkr + tax_pkr) FROM v_order_money
         WHERE status = 'pending'), 'adjust'
UNION ALL SELECT 6, 'Discounts (Sales reported list price)',
       -(SELECT SUM(discount_pkr) FROM v_order_money
         WHERE status = 'completed'), 'adjust'
UNION ALL SELECT 7, 'Tax included by Sales (not revenue)',
       -(SELECT SUM(tax_pkr) FROM v_order_money
         WHERE status = 'completed'), 'adjust'
UNION ALL SELECT 8, 'Partial returns on completed orders',
       -(SELECT SUM(returned_excl_tax_pkr) FROM v_order_money
         WHERE status = 'completed'), 'adjust'
UNION ALL SELECT 9, 'Governed net revenue (the agreed number)',
       (SELECT SUM(net_revenue_pkr) FROM v_order_money
        WHERE status = 'completed'), 'subtotal'
UNION ALL SELECT 10, 'Add: tax charged on completed orders (net of return tax)',
       (SELECT SUM(tax_net_pkr) FROM v_order_money
        WHERE status = 'completed'), 'adjust'
UNION ALL SELECT 11, 'Add: delivery fees on completed orders',
       (SELECT SUM(delivery_fee_pkr) FROM v_order_money
        WHERE status = 'completed'), 'adjust'
UNION ALL SELECT 12, 'Less: net cash movements after the 2026-11-30 cut-off',
       -(SELECT SUM(cash_after_cutoff_pkr) FROM v_order_money
         WHERE status = 'completed'), 'adjust'
UNION ALL SELECT 13, 'Less: still outstanding on completed orders (partial / unpaid)',
       -((SELECT SUM(invoiced_total_pkr) FROM v_order_money
          WHERE status = 'completed')
         - (SELECT SUM(cash_at_cutoff_pkr + cash_after_cutoff_pkr)
            FROM v_order_money WHERE status = 'completed')), 'adjust'
UNION ALL SELECT 14, 'Add: cash held on cancelled orders (prepaid, not yet refunded)',
       (SELECT SUM(cash_at_cutoff_pkr) FROM v_order_money
        WHERE status = 'cancelled'), 'adjust'
UNION ALL SELECT 15, 'Add: advances held on pending orders',
       (SELECT SUM(cash_at_cutoff_pkr) FROM v_order_money
        WHERE status = 'pending'), 'adjust'
UNION ALL SELECT 16, 'Add: cash held on returned orders (refund still pending)',
       (SELECT SUM(cash_at_cutoff_pkr) FROM v_order_money
        WHERE status = 'returned'), 'adjust'
UNION ALL SELECT 17, 'Report B (Finance, old definition: net cash collected)',
       (SELECT SUM(report_b_revenue_pkr) FROM v_report_b_old_monthly),
       'end';
