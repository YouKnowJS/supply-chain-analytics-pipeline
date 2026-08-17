DROP TABLE IF EXISTS stg_skus;
CREATE TABLE stg_skus AS
SELECT
    CAST(sku_id AS TEXT) AS sku_id,
    CAST(category AS TEXT) AS category,
    CAST(unit_cost AS REAL) AS unit_cost,
    CAST(case_pack AS INTEGER) AS case_pack,
    CAST(pick_capacity AS INTEGER) AS pick_capacity
FROM raw_skus;

DROP TABLE IF EXISTS stg_orders;
CREATE TABLE stg_orders AS
SELECT
    CAST(order_line_id AS TEXT) AS order_line_id,
    CAST(order_ts AS TEXT) AS order_ts,
    CAST(order_date AS TEXT) AS order_date,
    CAST(sku_id AS TEXT) AS sku_id,
    CAST(qty AS INTEGER) AS qty,
    CAST(warehouse_id AS TEXT) AS warehouse_id
FROM raw_orders;

DROP TABLE IF EXISTS stg_inventory_snapshot;
CREATE TABLE stg_inventory_snapshot AS
SELECT
    CAST(snapshot_date AS TEXT) AS snapshot_date,
    CAST(sku_id AS TEXT) AS sku_id,
    CAST(warehouse_id AS TEXT) AS warehouse_id,
    CAST(on_hand_qty AS INTEGER) AS on_hand_qty,
    CAST(reserved_qty AS INTEGER) AS reserved_qty,
    CAST(pick_face_qty AS INTEGER) AS pick_face_qty,
    CAST(pick_capacity AS INTEGER) AS pick_capacity
FROM raw_inventory_snapshot;
