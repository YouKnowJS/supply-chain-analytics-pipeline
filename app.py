"""Interactive presentation layer for the supply-chain analytics pipeline."""
from __future__ import annotations

import streamlit as st

from src.config import DB_PATH
from src.dashboard_data import (
    EXPLORER_TABLES, load_daily_outbound, load_demand_detail,
    load_demand_distribution, load_explorer_table, load_overview,
    load_priority_distribution, load_replenishment, load_warehouse_summary,
)
from src.pipeline import run_pipeline

PRIORITIES = ["P1_CRITICAL", "P2_HIGH", "P3_NORMAL", "HOLD", "DEPRIORITIZE"]


def set_preset(skus: int, days: int, lines: int) -> None:
    st.session_state.update(n_skus=skus, days=days, orders_per_day=lines)


def render_sidebar() -> bool:
    with st.sidebar:
        st.header("Pipeline Configuration")
        left, right = st.columns(2)
        left.button("Demo", use_container_width=True, on_click=set_preset, args=(5_000, 7, 5_000))
        right.button("Portfolio Scale", use_container_width=True, on_click=set_preset, args=(30_000, 14, 35_000))
        st.number_input("Number of SKUs", 100, 100_000, 30_000, 100, key="n_skus")
        st.number_input("Observation window (days)", 1, 90, 14, 1, key="days")
        st.number_input("Outbound order lines per day", 100, 100_000, 35_000, 100, key="orders_per_day")
        st.number_input("Random seed", 0, 2_147_483_647, 42, 1, key="seed")
        estimated = st.session_state.days * st.session_state.orders_per_day
        st.caption(f"This run will generate {estimated:,} outbound order lines. Portfolio scale is 30K SKUs × 35K lines/day × 14 days.")
        return st.button("Run Pipeline", type="primary", use_container_width=True)


def execute_pipeline() -> None:
    status = st.status("Running pipeline…", expanded=True)
    completed: set[str] = set()

    def progress(stage: str, message: str) -> None:
        stage_steps = {
            "running": [],
            "generation": ["Generate synthetic SKU master", "Generate outbound order lines", "Generate inventory snapshot"],
            "warehouse": ["Load staging tables", "Build dimensions and facts"],
            "analytics": ["Build analytics marts", "Run demand classification", "Run replenishment analytics"],
            "complete": ["Complete"],
        }
        status.write(f"**{message}**")
        for step in stage_steps[stage]:
            if step not in completed:
                status.write(f"✓ {step}")
                completed.add(step)

    try:
        result = run_pipeline(
            n_skus=st.session_state.n_skus, days=st.session_state.days,
            orders_per_day=st.session_state.orders_per_day, seed=st.session_state.seed,
            on_progress=progress,
        )
    except Exception as exc:
        status.update(label="Pipeline failed", state="error", expanded=True)
        st.error(f"Pipeline failed: {exc}")
        st.exception(exc)
    else:
        st.session_state.pipeline_result = result
        status.update(label="Pipeline complete", state="complete", expanded=False)
        st.success(f"Built {len(result['tables_built'])} core models from {result['order_lines_generated']:,} order lines.")


def metric_cards(kpis: dict[str, int | float]) -> None:
    cards = [
        ("Total SKUs", "sku_count"), ("Outbound Order Lines", "outbound_order_lines"),
        ("Warehouses", "warehouse_count"), ("Total Units Shipped", "outbound_units"),
        ("On-Hand Inventory", "on_hand_units"), ("Reserved Inventory", "reserved_units"),
        ("No-Demand SKUs", "no_demand_skus"), ("High-Demand SKUs", "high_demand_skus"),
        ("Replenishment Candidates", "replenishment_candidates"),
    ]
    for row_start in range(0, len(cards), 3):
        columns = st.columns(3)
        for column, (label, key) in zip(columns, cards[row_start:row_start + 3]):
            column.metric(label, f"{int(kpis[key]):,}")


def render_dashboard() -> None:
    kpis = load_overview(DB_PATH)
    st.header("Overview")
    metric_cards(kpis)
    demand_tab, replenishment_tab, warehouse_tab, explorer_tab, architecture_tab = st.tabs([
        "Demand Classification", "Inventory & Replenishment", "Warehouse View",
        "Data Explorer", "How the Pipeline Works",
    ])
    with demand_tab:
        distribution = load_demand_distribution(DB_PATH)
        st.subheader("Catalog demand profile")
        st.bar_chart(distribution.set_index("demand_class")["sku_count"], color="#2563EB")
        st.dataframe(distribution, use_container_width=True, hide_index=True)
        st.subheader("Highest-velocity SKUs")
        st.dataframe(load_demand_detail(DB_PATH), use_container_width=True, hide_index=True)
    with replenishment_tab:
        st.subheader("Which SKU needs replenishment—and why?")
        selected = st.multiselect("Priority", PRIORITIES, default=["P1_CRITICAL", "P2_HIGH"])
        st.dataframe(load_replenishment(DB_PATH, selected), use_container_width=True, hide_index=True)
        st.subheader("Priority distribution")
        priority = load_priority_distribution(DB_PATH)
        st.bar_chart(priority.set_index("replenishment_priority")["sku_count"], color="#D97706")
    with warehouse_tab:
        st.subheader("Warehouse operating summary")
        st.dataframe(load_warehouse_summary(DB_PATH), use_container_width=True, hide_index=True)
        st.subheader("Daily outbound trend")
        daily = load_daily_outbound(DB_PATH)
        st.line_chart(daily.set_index("order_date")[["order_lines", "units"]])
    with explorer_tab:
        table_label = st.selectbox("Dataset", list(EXPLORER_TABLES))
        count, rows = load_explorer_table(DB_PATH, table_label)
        st.caption(f"{count:,} total rows · showing the first {len(rows):,}")
        st.dataframe(rows, use_container_width=True, hide_index=True)
    with architecture_tab:
        st.subheader("How the Pipeline Works")
        st.markdown("""
        **Synthetic Data Generator** → **Raw Operational CSVs** → **SQLite Staging** →
        **Dimensions + Facts** → **Analytics Marts** → **Demand Classification** →
        **Replenishment Logic** → **Dashboard**

        - `fct_orders`: one row per synthetic outbound order line.
        - `fct_inventory_snapshot`: one row per generated SKU/location snapshot.
        - `mart_sku_demand`: one row per SKU over the observation window.
        - `mart_replenishment_priorities`: one row per SKU with deterministic coverage and priority logic.

        **Why the synthetic data is realistic:** demand follows a skewed long tail using SKU popularity weights;
        warehouses are selected with weighted distributions; outbound quantities stay small; inventory is partially
        derived from observed demand; and the seed makes every configuration reproducible. Popularity weights are
        generator controls only—downstream marts infer demand from actual generated order lines.
        """)


def main() -> None:
    st.set_page_config(page_title="Supply Chain Analytics Pipeline", page_icon="📦", layout="wide")
    st.title("Supply Chain Analytics Pipeline")
    st.caption("A reproducible synthetic-data pipeline and operational analytics workspace")
    if render_sidebar():
        execute_pipeline()
    if DB_PATH.exists():
        render_dashboard()
    else:
        st.info("Choose a configuration and click **Run Pipeline** to create the local analytics warehouse.")


if __name__ == "__main__":
    main()
