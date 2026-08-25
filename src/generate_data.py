"""Generate synthetic supply-chain data at realistic warehouse scale.

No employer or customer data is used. The generator creates 30K+ SKUs and
35K outbound order lines per day by default, with intentionally skewed demand
so low-demand SKU classification is meaningful.
"""
from __future__ import annotations

import argparse
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

try:
    from .config import RAW_DIR
except ImportError:  # Preserve direct script execution: python src/generate_data.py
    from config import RAW_DIR


def run_generation(
    n_skus: int = 30_000,
    days: int = 14,
    orders_per_day: int = 35_000,
    seed: int = 42,
    output_dir: Path = RAW_DIR,
) -> dict[str, object]:
    """Generate the three source extracts and return execution metadata."""
    if n_skus < 1 or days < 1 or orders_per_day < 1:
        raise ValueError("n_skus, days, and orders_per_day must all be positive")

    output_dir = Path(output_dir)
    rng = np.random.default_rng(seed)
    output_dir.mkdir(parents=True, exist_ok=True)
    start = date.today() - timedelta(days=days)

    skus = build_skus(n_skus, rng)
    orders = build_orders(skus, days, orders_per_day, start, rng)
    inventory = build_inventory(skus, orders, rng)

    skus.drop(columns=["popularity_weight"]).to_csv(output_dir / "skus.csv", index=False)
    orders.to_csv(output_dir / "orders.csv", index=False)
    inventory.to_csv(output_dir / "inventory_snapshot.csv", index=False)

    return {
        "skus_generated": len(skus),
        "order_lines_generated": len(orders),
        "inventory_rows_generated": len(inventory),
        "days": days,
        "output_dir": output_dir,
    }


def build_skus(n_skus: int, rng: np.random.Generator) -> pd.DataFrame:
    sku_ids = [f"SKU-{i:05d}" for i in range(1, n_skus + 1)]
    categories = rng.choice(
        ["Electronics", "Home", "Beauty", "Toys", "Apparel", "Accessories"],
        size=n_skus,
        p=[0.22, 0.18, 0.14, 0.12, 0.2, 0.14],
    )
    unit_cost = np.round(rng.lognormal(mean=3.0, sigma=0.7, size=n_skus), 2)
    case_pack = rng.choice([1, 2, 4, 6, 12, 24], size=n_skus, p=[0.08, 0.08, 0.18, 0.18, 0.32, 0.16])
    pick_capacity = rng.integers(12, 180, size=n_skus)

    # Zipf-like popularity: a small portion of SKUs drive much of outbound demand.
    popularity = rng.zipf(a=1.55, size=n_skus).astype(float)
    popularity = 1 / popularity
    popularity /= popularity.sum()

    return pd.DataFrame(
        {
            "sku_id": sku_ids,
            "category": categories,
            "unit_cost": unit_cost,
            "case_pack": case_pack,
            "pick_capacity": pick_capacity,
            "popularity_weight": popularity,
        }
    )


def build_orders(
    skus: pd.DataFrame,
    days: int,
    orders_per_day: int,
    start_date: date,
    rng: np.random.Generator,
) -> pd.DataFrame:
    frames: list[pd.DataFrame] = []
    sku_ids = skus["sku_id"].to_numpy()
    weights = skus["popularity_weight"].to_numpy()
    warehouses = np.array(["ONT-01", "ONT-02", "LAX-01"])

    for day_idx in range(days):
        current_date = start_date + timedelta(days=day_idx)
        # Use a fixed daily target so the portfolio-scale run is reproducible.
        n = orders_per_day
        chosen = rng.choice(sku_ids, size=n, p=weights)
        qty = rng.choice([1, 1, 1, 1, 2, 2, 3, 4], size=n)
        hour = rng.choice(np.arange(24), size=n, p=np.array([
            .01,.005,.005,.005,.005,.01,.02,.04,.06,.07,.07,.07,
            .07,.07,.065,.065,.06,.055,.05,.045,.04,.035,.025,.015
        ]) / np.sum([
            .01,.005,.005,.005,.005,.01,.02,.04,.06,.07,.07,.07,
            .07,.07,.065,.065,.06,.055,.05,.045,.04,.035,.025,.015
        ]))
        ts = pd.to_datetime(current_date) + pd.to_timedelta(hour, unit="h") + pd.to_timedelta(rng.integers(0, 3600, size=n), unit="s")
        frames.append(
            pd.DataFrame(
                {
                    "order_line_id": [f"OL-{day_idx:03d}-{i:06d}" for i in range(n)],
                    "order_ts": ts,
                    "order_date": pd.to_datetime(current_date),
                    "sku_id": chosen,
                    "qty": qty,
                    "warehouse_id": rng.choice(warehouses, size=n, p=[0.48, 0.32, 0.20]),
                }
            )
        )
    return pd.concat(frames, ignore_index=True)


def build_inventory(skus: pd.DataFrame, orders: pd.DataFrame, rng: np.random.Generator) -> pd.DataFrame:
    demand = orders.groupby("sku_id", as_index=False)["qty"].sum().rename(columns={"qty": "period_demand"})
    base = skus.merge(demand, on="sku_id", how="left").fillna({"period_demand": 0})
    daily_est = base["period_demand"] / max(1, orders["order_date"].nunique())
    safety_days = rng.uniform(1.2, 8.0, size=len(base))
    on_hand = np.maximum(0, np.round(daily_est * safety_days + rng.normal(4, 8, size=len(base)))).astype(int)
    reserved = np.minimum(on_hand, rng.poisson(np.maximum(daily_est * 0.15, 0.1))).astype(int)
    pick_face = np.minimum(on_hand, np.maximum(0, np.round(base["pick_capacity"] * rng.uniform(0.08, 0.95, size=len(base))))).astype(int)

    return pd.DataFrame(
        {
            "snapshot_date": orders["order_date"].max(),
            "sku_id": base["sku_id"],
            "warehouse_id": rng.choice(["ONT-01", "ONT-02", "LAX-01"], size=len(base), p=[0.48, 0.32, 0.20]),
            "on_hand_qty": on_hand,
            "reserved_qty": reserved,
            "pick_face_qty": pick_face,
            "pick_capacity": base["pick_capacity"].astype(int),
        }
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--skus", type=int, default=30_000)
    parser.add_argument("--days", type=int, default=14)
    parser.add_argument("--orders-per-day", type=int, default=35_000)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--output-dir", type=Path, default=RAW_DIR)
    args = parser.parse_args()

    result = run_generation(args.skus, args.days, args.orders_per_day, args.seed, args.output_dir)
    print(f"Generated {result['skus_generated']:,} SKUs")
    print(f"Generated {result['order_lines_generated']:,} outbound order lines across {args.days} days")
    print(f"Average outbound order lines/day: {result['order_lines_generated']/args.days:,.0f}")
    print(f"Files written to: {result['output_dir']}")


if __name__ == "__main__":
    main()
