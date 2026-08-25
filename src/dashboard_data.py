"""Read-only data access for the Streamlit presentation layer."""
from __future__ import annotations

import sqlite3
from pathlib import Path

import pandas as pd

EXPLORER_TABLES = {
    "SKU Master": "dim_sku",
    "Orders / Fact Orders": "fct_orders",
    "Inventory Snapshot": "fct_inventory_snapshot",
    "Demand Mart": "mart_sku_demand",
    "Replenishment Mart": "mart_replenishment_priorities",
}


def _query(db_path: Path, sql: str, params: tuple[object, ...] = ()) -> pd.DataFrame:
    with sqlite3.connect(db_path) as con:
        return pd.read_sql_query(sql, con, params=params)


def load_overview(db_path: Path) -> dict[str, int | float]:
    row = _query(db_path, """
        SELECT k.*,
               (SELECT COUNT(DISTINCT warehouse_id) FROM fct_orders) AS warehouse_count,
               (SELECT COALESCE(SUM(on_hand_qty), 0) FROM fct_inventory_snapshot) AS on_hand_units,
               (SELECT COALESCE(SUM(reserved_qty), 0) FROM fct_inventory_snapshot) AS reserved_units,
               (SELECT COUNT(*) FROM mart_sku_demand WHERE demand_class = 'HIGH') AS high_demand_skus,
               (SELECT COUNT(*) FROM mart_sku_demand WHERE demand_class = 'NO_DEMAND') AS no_demand_skus,
               (SELECT COUNT(*) FROM mart_replenishment_priorities
                WHERE suggested_replenishment_qty > 0) AS replenishment_candidates
        FROM mart_kpis k
    """).iloc[0]
    return row.to_dict()


def load_demand_distribution(db_path: Path) -> pd.DataFrame:
    return _query(db_path, """
        SELECT demand_class, COUNT(*) AS sku_count,
               ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1) AS catalog_pct,
               SUM(period_units) AS period_units
        FROM mart_sku_demand
        GROUP BY demand_class
        ORDER BY CASE demand_class WHEN 'HIGH' THEN 1 WHEN 'MEDIUM' THEN 2
                                  WHEN 'LOW' THEN 3 ELSE 4 END
    """)


def load_demand_detail(db_path: Path, limit: int = 100) -> pd.DataFrame:
    return _query(db_path, """
        SELECT sku_id, category, period_units, active_days, total_days,
               avg_daily_units, peak_daily_units, demand_class
        FROM mart_sku_demand
        ORDER BY period_units DESC, sku_id
        LIMIT ?
    """, (limit,))


def load_replenishment(db_path: Path, priorities: list[str], limit: int = 500) -> pd.DataFrame:
    if not priorities:
        return pd.DataFrame()
    placeholders = ",".join("?" for _ in priorities)
    return _query(db_path, f"""
        SELECT sku_id, category, demand_class, avg_daily_units, available_qty,
               pick_face_qty, pick_capacity, days_of_supply, pick_face_fill_rate,
               replenishment_priority, suggested_replenishment_qty
        FROM mart_replenishment_priorities
        WHERE replenishment_priority IN ({placeholders})
        ORDER BY CASE replenishment_priority WHEN 'P1_CRITICAL' THEN 1
                 WHEN 'P2_HIGH' THEN 2 WHEN 'P3_NORMAL' THEN 3
                 WHEN 'HOLD' THEN 4 ELSE 5 END,
                 suggested_replenishment_qty DESC, avg_daily_units DESC
        LIMIT ?
    """, (*priorities, limit))


def load_priority_distribution(db_path: Path) -> pd.DataFrame:
    return _query(db_path, """
        SELECT replenishment_priority, COUNT(*) AS sku_count
        FROM mart_replenishment_priorities
        GROUP BY replenishment_priority
        ORDER BY CASE replenishment_priority WHEN 'P1_CRITICAL' THEN 1
                 WHEN 'P2_HIGH' THEN 2 WHEN 'P3_NORMAL' THEN 3
                 WHEN 'HOLD' THEN 4 ELSE 5 END
    """)


def load_warehouse_summary(db_path: Path) -> pd.DataFrame:
    return _query(db_path, """
        WITH outbound AS (
            SELECT warehouse_id, COUNT(*) AS order_lines, COUNT(DISTINCT sku_id) AS outbound_skus,
                   SUM(qty) AS outbound_units FROM fct_orders GROUP BY warehouse_id
        ), inventory AS (
            SELECT warehouse_id, COUNT(DISTINCT sku_id) AS inventory_skus,
                   SUM(on_hand_qty) AS on_hand_units, SUM(available_qty) AS available_units
            FROM fct_inventory_snapshot GROUP BY warehouse_id
        ), candidates AS (
            SELECT i.warehouse_id, COUNT(*) AS replenishment_candidates
            FROM fct_inventory_snapshot i
            JOIN mart_replenishment_priorities r ON r.sku_id = i.sku_id
            WHERE r.suggested_replenishment_qty > 0 GROUP BY i.warehouse_id
        )
        SELECT o.warehouse_id, o.order_lines, o.outbound_skus, o.outbound_units,
               COALESCE(i.inventory_skus, 0) AS inventory_skus,
               COALESCE(i.on_hand_units, 0) AS on_hand_units,
               COALESCE(i.available_units, 0) AS available_units,
               COALESCE(c.replenishment_candidates, 0) AS replenishment_candidates
        FROM outbound o LEFT JOIN inventory i USING (warehouse_id)
        LEFT JOIN candidates c USING (warehouse_id) ORDER BY o.warehouse_id
    """)


def load_daily_outbound(db_path: Path) -> pd.DataFrame:
    data = _query(db_path, """
        SELECT order_date, COUNT(*) AS order_lines, SUM(qty) AS units
        FROM fct_orders GROUP BY order_date ORDER BY order_date
    """)
    data["order_date"] = pd.to_datetime(data["order_date"])
    return data


def load_explorer_table(db_path: Path, label: str, limit: int = 100) -> tuple[int, pd.DataFrame]:
    table = EXPLORER_TABLES[label]
    count = int(_query(db_path, f'SELECT COUNT(*) AS n FROM "{table}"').iloc[0, 0])
    return count, _query(db_path, f'SELECT * FROM "{table}" LIMIT ?', (limit,))
