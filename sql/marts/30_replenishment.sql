DROP TABLE IF EXISTS mart_replenishment_priorities;
CREATE TABLE mart_replenishment_priorities AS
WITH inv AS (
    SELECT
        sku_id,
        SUM(available_qty) AS available_qty,
        SUM(pick_face_qty) AS pick_face_qty,
        SUM(pick_capacity) AS pick_capacity
    FROM fct_inventory_snapshot
    GROUP BY sku_id
),
base AS (
    SELECT
        d.sku_id,
        d.category,
        d.demand_class,
        d.avg_daily_units,
        d.period_units,
        COALESCE(i.available_qty, 0) AS available_qty,
        COALESCE(i.pick_face_qty, 0) AS pick_face_qty,
        COALESCE(i.pick_capacity, 0) AS pick_capacity,
        ROUND(CAST(COALESCE(i.available_qty, 0) AS REAL) / NULLIF(d.avg_daily_units, 0), 2) AS days_of_supply,
        ROUND(CAST(COALESCE(i.pick_face_qty, 0) AS REAL) / NULLIF(i.pick_capacity, 0), 3) AS pick_face_fill_rate
    FROM mart_sku_demand d
    LEFT JOIN inv i ON d.sku_id = i.sku_id
)
SELECT
    *,
    CASE
        WHEN demand_class IN ('NO_DEMAND', 'LOW') AND available_qty > 0 THEN 'DEPRIORITIZE'
        WHEN avg_daily_units > 0 AND (days_of_supply < 1.0 OR pick_face_fill_rate < 0.20) THEN 'P1_CRITICAL'
        WHEN avg_daily_units > 0 AND (days_of_supply < 2.5 OR pick_face_fill_rate < 0.45) THEN 'P2_HIGH'
        WHEN avg_daily_units > 0 AND (days_of_supply < 5.0 OR pick_face_fill_rate < 0.70) THEN 'P3_NORMAL'
        ELSE 'HOLD'
    END AS replenishment_priority,
    CASE
        WHEN CAST(avg_daily_units * 3 - pick_face_qty AS INTEGER) > 0
            THEN CAST(avg_daily_units * 3 - pick_face_qty + 0.999 AS INTEGER)
        ELSE 0
    END AS suggested_replenishment_qty
FROM base;

CREATE INDEX IF NOT EXISTS idx_replenishment_priority ON mart_replenishment_priorities(replenishment_priority);
