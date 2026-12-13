-- Semantic layer 09: governed product/category metrics (completed).
CREATE VIEW v_product_metrics AS
SELECT p.product_id, p.product_name, p.category,
       COALESCE(SUM(l.qty - l.returned_qty), 0) AS units_sold_net,
       COALESCE(SUM(l.gross_pkr), 0) AS gross_pkr,
       COALESCE(SUM(l.discount_pkr), 0) AS discounts_pkr,
       COALESCE(SUM(l.gross_pkr - l.discount_pkr
                    - l.returned_excl_tax_pkr), 0) AS net_revenue_pkr,
       COALESCE(SUM(l.gross_pkr - l.discount_pkr
                    - l.returned_excl_tax_pkr - l.cogs_net_pkr), 0)
           AS gross_margin_pkr,
       COALESCE(SUM(l.returned_qty), 0) AS units_returned
FROM products p
LEFT JOIN v_order_lines l
       ON l.product_id = p.product_id AND l.status = 'completed'
GROUP BY p.product_id, p.product_name, p.category;
