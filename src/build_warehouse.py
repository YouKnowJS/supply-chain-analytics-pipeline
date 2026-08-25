from __future__ import annotations

import sqlite3
from pathlib import Path
import pandas as pd

try:
    from .config import DB_PATH, RAW_DIR, SQL_DIR
except ImportError:  # Preserve direct script execution: python src/build_warehouse.py
    from config import DB_PATH, RAW_DIR, SQL_DIR


def execute_script(con: sqlite3.Connection, path) -> None:
    con.executescript(path.read_text(encoding="utf-8"))


def build(
    raw_dir: Path = RAW_DIR,
    db_path: Path = DB_PATH,
    sql_dir: Path = SQL_DIR,
) -> dict[str, object]:
    """Build the SQLite warehouse from source extracts.

    The database is assembled at a temporary path and moved into place only
    after every SQL model succeeds, preserving the last good build on failure.
    """
    raw_dir, db_path, sql_dir = Path(raw_dir), Path(db_path), Path(sql_dir)
    required = [raw_dir / "skus.csv", raw_dir / "orders.csv", raw_dir / "inventory_snapshot.csv"]
    missing = [str(p) for p in required if not p.exists()]
    if missing:
        raise FileNotFoundError(f"Missing raw files: {missing}. Run generate_data.py first.")

    db_path.parent.mkdir(parents=True, exist_ok=True)
    temp_db_path = db_path.with_suffix(db_path.suffix + ".building")
    if temp_db_path.exists():
        temp_db_path.unlink()
    con = sqlite3.connect(temp_db_path)
    try:
        skus = pd.read_csv(raw_dir / "skus.csv")
        orders = pd.read_csv(raw_dir / "orders.csv")
        inventory = pd.read_csv(raw_dir / "inventory_snapshot.csv")

        orders["order_ts"] = pd.to_datetime(orders["order_ts"]).dt.strftime("%Y-%m-%d %H:%M:%S")
        orders["order_date"] = pd.to_datetime(orders["order_date"]).dt.strftime("%Y-%m-%d")
        inventory["snapshot_date"] = pd.to_datetime(inventory["snapshot_date"]).dt.strftime("%Y-%m-%d")

        # Land source-shaped extracts first, then normalize them through the
        # explicit SQL staging layer before applying dimensional models.
        skus.to_sql("raw_skus", con, if_exists="replace", index=False)
        orders.to_sql("raw_orders", con, if_exists="replace", index=False, chunksize=50_000)
        inventory.to_sql("raw_inventory_snapshot", con, if_exists="replace", index=False)

        execute_script(con, sql_dir / "staging" / "01_staging.sql")

        for filename in ["10_dimensions_facts.sql", "20_sku_demand.sql", "30_replenishment.sql", "40_kpis.sql"]:
            execute_script(con, sql_dir / "marts" / filename)
        con.commit()

        kpis = pd.read_sql_query("SELECT * FROM mart_kpis", con)
    except Exception:
        con.close()
        temp_db_path.unlink(missing_ok=True)
        raise
    else:
        con.close()
    temp_db_path.replace(db_path)
    print(kpis.to_string(index=False))
    print(f"Warehouse built at {db_path}")
    tables = [
        "dim_sku", "fct_orders", "fct_inventory_snapshot",
        "mart_sku_demand", "mart_replenishment_priorities", "mart_kpis",
    ]
    return {"database_path": db_path, "tables_built": tables, **kpis.iloc[0].to_dict()}


if __name__ == "__main__":
    build()
