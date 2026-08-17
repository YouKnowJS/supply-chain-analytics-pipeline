from __future__ import annotations

import sqlite3
import sys
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from config import DB_PATH  # noqa: E402
from ai_summary import build_summary  # noqa: E402

st.set_page_config(page_title="Supply Chain Analytics Pipeline", layout="wide")
st.title("Supply Chain Analytics Pipeline")
st.caption("Synthetic data only · 30K+ SKUs · high-volume outbound operations")

if not DB_PATH.exists():
    st.error("Warehouse database not found. Run the data generator and warehouse build first.")
    st.stop()

con = sqlite3.connect(DB_PATH)
kpis = pd.read_sql_query("SELECT * FROM mart_kpis", con).iloc[0]

c1, c2, c3, c4 = st.columns(4)
c1.metric("SKUs", f"{int(kpis.sku_count):,}")
c2.metric("Avg order lines/day", f"{int(kpis.avg_order_lines_per_day):,}")
c3.metric("Low / no-demand SKUs", f"{int(kpis.low_demand_skus):,}")
c4.metric("Critical replenishment", f"{int(kpis.critical_replenishment_skus):,}")

st.subheader("AI-assisted operational summary")
st.info(build_summary())

st.subheader("Demand classification")
demand = pd.read_sql_query("""
    SELECT demand_class, COUNT(*) AS sku_count, SUM(period_units) AS units
    FROM mart_sku_demand
    GROUP BY demand_class
    ORDER BY units DESC
""", con)
fig = px.bar(demand, x="demand_class", y="sku_count", hover_data=["units"], title="SKU count by demand class")
st.plotly_chart(fig, use_container_width=True)

st.subheader("Replenishment priorities")
priority = pd.read_sql_query("""
    SELECT replenishment_priority, COUNT(*) AS sku_count
    FROM mart_replenishment_priorities
    GROUP BY replenishment_priority
    ORDER BY CASE replenishment_priority
        WHEN 'P1_CRITICAL' THEN 1 WHEN 'P2_HIGH' THEN 2 WHEN 'P3_NORMAL' THEN 3
        WHEN 'HOLD' THEN 4 ELSE 5 END
""", con)
fig2 = px.bar(priority, x="replenishment_priority", y="sku_count", title="SKU count by replenishment priority")
st.plotly_chart(fig2, use_container_width=True)

st.subheader("Priority work queue")
selected = st.multiselect(
    "Priority",
    ["P1_CRITICAL", "P2_HIGH", "P3_NORMAL", "HOLD", "DEPRIORITIZE"],
    default=["P1_CRITICAL", "P2_HIGH"],
)
if selected:
    placeholders = ",".join(["?"] * len(selected))
    queue = pd.read_sql_query(
        f"""
        SELECT sku_id, category, demand_class, avg_daily_units, available_qty,
               days_of_supply, pick_face_fill_rate, replenishment_priority,
               suggested_replenishment_qty
        FROM mart_replenishment_priorities
        WHERE replenishment_priority IN ({placeholders})
        ORDER BY CASE replenishment_priority
            WHEN 'P1_CRITICAL' THEN 1 WHEN 'P2_HIGH' THEN 2 WHEN 'P3_NORMAL' THEN 3
            WHEN 'HOLD' THEN 4 ELSE 5 END,
            avg_daily_units DESC
        LIMIT 500
        """,
        con,
        params=selected,
    )
    st.dataframe(queue, use_container_width=True, hide_index=True)

st.subheader("Daily outbound trend")
daily = pd.read_sql_query("""
    SELECT order_date, COUNT(*) AS order_lines, SUM(qty) AS units
    FROM fct_orders
    GROUP BY order_date
    ORDER BY order_date
""", con)
daily["order_date"] = pd.to_datetime(daily["order_date"])
st.line_chart(daily.set_index("order_date")[["order_lines", "units"]])

con.close()
