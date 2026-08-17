from __future__ import annotations

import sqlite3
import pandas as pd

from config import DB_PATH, RAW_DIR, SQL_DIR


def execute_script(con: sqlite3.Connection, path) -> None:
    con.executescript(path.read_text(encoding="utf-8"))


def build() -> None:
    required = [RAW_DIR / "skus.csv", RAW_DIR / "orders.csv", RAW_DIR / "inventory_snapshot.csv"]
    missing = [str(p) for p in required if not p.exists()]
    if missing:
        raise FileNotFoundError(f"Missing raw files: {missing}. Run generate_data.py first.")

    if DB_PATH.exists():
        DB_PATH.unlink()

    con = sqlite3.connect(DB_PATH)
    try:
        skus = pd.read_csv(RAW_DIR / "skus.csv")
        orders = pd.read_csv(RAW_DIR / "orders.csv")
        inventory = pd.read_csv(RAW_DIR / "inventory_snapshot.csv")

        orders["order_ts"] = pd.to_datetime(orders["order_ts"]).dt.strftime("%Y-%m-%d %H:%M:%S")
        orders["order_date"] = pd.to_datetime(orders["order_date"]).dt.strftime("%Y-%m-%d")
        inventory["snapshot_date"] = pd.to_datetime(inventory["snapshot_date"]).dt.strftime("%Y-%m-%d")

        # Land source-shaped extracts first, then normalize them through the
        # explicit SQL staging layer before applying dimensional models.
        skus.to_sql("raw_skus", con, if_exists="replace", index=False)
        orders.to_sql("raw_orders", con, if_exists="replace", index=False, chunksize=50_000)
        inventory.to_sql("raw_inventory_snapshot", con, if_exists="replace", index=False)

        execute_script(con, SQL_DIR / "staging" / "01_staging.sql")

        for filename in ["10_dimensions_facts.sql", "20_sku_demand.sql", "30_replenishment.sql", "40_kpis.sql"]:
            execute_script(con, SQL_DIR / "marts" / filename)
        con.commit()

        kpis = pd.read_sql_query("SELECT * FROM mart_kpis", con)
        print(kpis.to_string(index=False))
        print(f"Warehouse built at {DB_PATH}")
    finally:
        con.close()


if __name__ == "__main__":
    build()
