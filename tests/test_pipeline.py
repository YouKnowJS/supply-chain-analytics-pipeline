import sqlite3
import sys
from pathlib import Path

import pytest
import subprocess

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from config import DB_PATH  # noqa: E402
from src.pipeline import run_pipeline


@pytest.fixture(scope="module")
def con():
    if not DB_PATH.exists():
        subprocess.run(
            [sys.executable, "src/generate_data.py", "--skus", "500", "--days", "3", "--orders-per-day", "1000"],
            cwd=ROOT,
            check=True,
        )
        subprocess.run([sys.executable, "src/build_warehouse.py"], cwd=ROOT, check=True)
    c = sqlite3.connect(DB_PATH)
    yield c
    c.close()


def scalar(con, query):
    return con.execute(query).fetchone()[0]


def test_sku_dimension_not_empty(con):
    assert scalar(con, "SELECT COUNT(*) FROM dim_sku") > 0


def test_orders_have_positive_quantities(con):
    assert scalar(con, "SELECT COUNT(*) FROM fct_orders WHERE qty <= 0") == 0


def test_demand_classes_are_expected(con):
    classes = {r[0] for r in con.execute("SELECT DISTINCT demand_class FROM mart_sku_demand").fetchall()}
    assert classes <= {"NO_DEMAND", "LOW", "MEDIUM", "HIGH"}


def test_every_sku_is_classified(con):
    assert scalar(con, "SELECT COUNT(*) FROM dim_sku") == scalar(con, "SELECT COUNT(*) FROM mart_sku_demand")


def test_replenishment_quantities_nonnegative(con):
    assert scalar(con, "SELECT COUNT(*) FROM mart_replenishment_priorities WHERE suggested_replenishment_qty < 0") == 0


def test_order_skus_have_dimension_records(con):
    assert scalar(con, """
        SELECT COUNT(*)
        FROM fct_orders o
        LEFT JOIN dim_sku s ON s.sku_id = o.sku_id
        WHERE s.sku_id IS NULL
    """) == 0


def test_low_demand_classification_is_populated(con):
    assert scalar(con, "SELECT COUNT(*) FROM mart_sku_demand WHERE demand_class IN ('LOW', 'NO_DEMAND')") > 0


def test_replenishment_output_is_populated(con):
    assert scalar(con, "SELECT COUNT(*) FROM mart_replenishment_priorities") == scalar(con, "SELECT COUNT(*) FROM dim_sku")


def test_kpi_layer_matches_fact_grain(con):
    assert scalar(con, "SELECT outbound_order_lines FROM mart_kpis") == scalar(con, "SELECT COUNT(*) FROM fct_orders")


def test_programmatic_pipeline_builds_expected_models(tmp_path):
    raw_dir = tmp_path / "raw"
    db_path = tmp_path / "warehouse" / "test.sqlite"
    events = []
    result = run_pipeline(
        n_skus=100,
        days=2,
        orders_per_day=100,
        seed=7,
        raw_dir=raw_dir,
        db_path=db_path,
        on_progress=lambda stage, _message: events.append(stage),
    )

    assert result["skus_generated"] == 100
    assert result["order_lines_generated"] == 200
    assert db_path.exists()
    assert events[-1] == "complete"
    with sqlite3.connect(db_path) as built:
        tables = {row[0] for row in built.execute(
            "SELECT name FROM sqlite_master WHERE type IN ('table', 'view')"
        )}
    assert {"fct_orders", "mart_sku_demand", "mart_replenishment_priorities", "mart_kpis"} <= tables
