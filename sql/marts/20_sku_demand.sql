DROP TABLE IF EXISTS mart_sku_demand;
CREATE TABLE mart_sku_demand AS
WITH daily AS (
    SELECT
        sku_id,
        order_date,
        SUM(qty) AS units
    FROM fct_orders
    GROUP BY sku_id, order_date
),
agg AS (
    SELECT
        sku_id,
        SUM(units) AS period_units,
        AVG(units) AS avg_units_on_active_day,
        COUNT(DISTINCT order_date) AS active_days,
        MAX(units) AS peak_daily_units
    FROM daily
    GROUP BY sku_id
),
calendar AS (
    SELECT COUNT(DISTINCT order_date) AS total_days FROM fct_orders
)
SELECT
    s.sku_id,
    s.category,
    COALESCE(a.period_units, 0) AS period_units,
    COALESCE(a.active_days, 0) AS active_days,
    c.total_days,
    ROUND(CAST(COALESCE(a.period_units, 0) AS REAL) / NULLIF(c.total_days, 0), 3) AS avg_daily_units,
    COALESCE(a.peak_daily_units, 0) AS peak_daily_units,
    CASE
        WHEN COALESCE(a.period_units, 0) = 0 THEN 'NO_DEMAND'
        WHEN CAST(COALESCE(a.period_units, 0) AS REAL) / NULLIF(c.total_days, 0) < 0.15 THEN 'LOW'
        WHEN CAST(COALESCE(a.period_units, 0) AS REAL) / NULLIF(c.total_days, 0) < 1.0 THEN 'MEDIUM'
        ELSE 'HIGH'
    END AS demand_class
FROM dim_sku s
LEFT JOIN agg a ON s.sku_id = a.sku_id
CROSS JOIN calendar c;

CREATE INDEX IF NOT EXISTS idx_mart_sku_demand_class ON mart_sku_demand(demand_class);
