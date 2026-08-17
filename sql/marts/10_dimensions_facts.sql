DROP TABLE IF EXISTS dim_sku;
CREATE TABLE dim_sku AS
SELECT DISTINCT
    sku_id,
    category,
    unit_cost,
    case_pack,
    pick_capacity
FROM stg_skus;

DROP TABLE IF EXISTS fct_orders;
CREATE TABLE fct_orders AS SELECT * FROM stg_orders;

DROP TABLE IF EXISTS fct_inventory_snapshot;
CREATE TABLE fct_inventory_snapshot AS
SELECT
    snapshot_date,
    sku_id,
    warehouse_id,
    on_hand_qty,
    reserved_qty,
    CASE WHEN on_hand_qty - reserved_qty > 0 THEN on_hand_qty - reserved_qty ELSE 0 END AS available_qty,
    pick_face_qty,
    pick_capacity
FROM stg_inventory_snapshot;

CREATE INDEX IF NOT EXISTS idx_fct_orders_sku_date ON fct_orders(sku_id, order_date);
CREATE INDEX IF NOT EXISTS idx_inventory_sku ON fct_inventory_snapshot(sku_id);
