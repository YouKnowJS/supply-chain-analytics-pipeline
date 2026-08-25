"""Reusable orchestration for the supply-chain analytics pipeline."""
from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from .build_warehouse import build
from .config import DB_PATH, RAW_DIR
from .generate_data import run_generation

ProgressCallback = Callable[[str, str], None]


def run_pipeline(
    n_skus: int = 30_000,
    days: int = 14,
    orders_per_day: int = 35_000,
    seed: int = 42,
    raw_dir: Path = RAW_DIR,
    db_path: Path = DB_PATH,
    on_progress: ProgressCallback | None = None,
) -> dict[str, object]:
    """Generate source data, build all warehouse models, and return metadata."""
    notify = on_progress or (lambda _stage, _message: None)
    notify("running", "Generating SKU master, outbound orders, and inventory snapshot")
    generated = run_generation(n_skus, days, orders_per_day, seed, raw_dir)
    notify("generation", "Synthetic source extracts generated")
    notify("running", "Loading staging tables and building warehouse models")
    warehouse = build(raw_dir=raw_dir, db_path=db_path)
    notify("warehouse", "Staging tables, dimensions, and facts built")
    notify("analytics", "Analytics, demand, and replenishment marts built")
    result = {**generated, **warehouse, "seed": seed}
    notify("complete", "Pipeline complete")
    return result
