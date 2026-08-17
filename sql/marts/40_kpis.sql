DROP VIEW IF EXISTS mart_kpis;
CREATE VIEW mart_kpis AS
SELECT
    (SELECT COUNT(*) FROM dim_sku) AS sku_count,
    (SELECT COUNT(*) FROM fct_orders) AS outbound_order_lines,
    (SELECT ROUND(CAST(COUNT(*) AS REAL) / COUNT(DISTINCT order_date), 0) FROM fct_orders) AS avg_order_lines_per_day,
    (SELECT SUM(qty) FROM fct_orders) AS outbound_units,
    (SELECT COUNT(*) FROM mart_sku_demand WHERE demand_class IN ('LOW','NO_DEMAND')) AS low_demand_skus,
    (SELECT COUNT(*) FROM mart_replenishment_priorities WHERE replenishment_priority = 'P1_CRITICAL') AS critical_replenishment_skus;
