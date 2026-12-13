-- Semantic layer 03: one row per order line, money defined once.
-- gross = qty * list price (excl. tax, before discount);
-- net_excl_tax = gross - discount; returns are joined per line so
-- units and value can be stated net of returns everywhere.
CREATE VIEW v_order_lines AS
SELECT i.item_id, i.order_id, o.customer_id, o.status,
       o.order_month_pkt, i.product_id, p.category,
       i.qty, i.unit_price_pkr,
       i.qty * i.unit_price_pkr                    AS gross_pkr,
       i.discount_pkr,
       i.tax_pkr,
       i.qty * i.unit_price_pkr - i.discount_pkr   AS net_excl_tax_pkr,
       COALESCE(r.returned_qty, 0)                  AS returned_qty,
       COALESCE(r.refund_excl_tax_pkr, 0)           AS returned_excl_tax_pkr,
       COALESCE(r.refund_tax_pkr, 0)                 AS returned_tax_pkr,
       (i.qty - COALESCE(r.returned_qty, 0)) * p.cost_pkr AS cogs_net_pkr
FROM order_items i
JOIN v_orders_deduped o ON o.order_id = i.order_id
JOIN products p         ON p.product_id = i.product_id
LEFT JOIN (
    SELECT item_id, SUM(returned_qty)        AS returned_qty,
           SUM(refund_excl_tax_pkr)          AS refund_excl_tax_pkr,
           SUM(refund_tax_pkr)               AS refund_tax_pkr
    FROM returns GROUP BY item_id
) r ON r.item_id = i.item_id;
