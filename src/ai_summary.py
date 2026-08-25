"""Optional AI executive summary for warehouse KPIs.

If OPENAI_API_KEY is not set, the module returns a deterministic local summary.
The pipeline never depends on an LLM for core classifications or priorities.
"""
from __future__ import annotations

import os
import sqlite3
import pandas as pd
from dotenv import load_dotenv

try:
    from .config import DB_PATH
except ImportError:  # Preserve direct script execution: python src/ai_summary.py
    from config import DB_PATH


def get_metrics() -> dict:
    con = sqlite3.connect(DB_PATH)
    try:
        return pd.read_sql_query("SELECT * FROM mart_kpis", con).iloc[0].to_dict()
    finally:
        con.close()


def local_summary(m: dict) -> str:
    return (
        f"The warehouse model contains {int(m['sku_count']):,} SKUs and averages "
        f"{int(m['avg_order_lines_per_day']):,} outbound order lines per day. "
        f"{int(m['low_demand_skus']):,} SKUs are classified as low/no demand, while "
        f"{int(m['critical_replenishment_skus']):,} currently require critical replenishment attention. "
        "Operational focus should be on protecting high-velocity pick faces while avoiding unnecessary movement for low-demand inventory."
    )


def build_summary() -> str:
    load_dotenv()
    m = get_metrics()
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        return local_summary(m)

    from openai import OpenAI

    client = OpenAI(api_key=api_key)
    prompt = (
        "You are an operations analytics assistant. Summarize these warehouse KPIs in 3 concise sentences, "
        "highlighting replenishment risk and low-demand inventory. Do not invent metrics.\n"
        f"KPIs: {m}"
    )
    response = client.responses.create(model=os.getenv("OPENAI_MODEL", "gpt-5-mini"), input=prompt)
    return response.output_text.strip()


if __name__ == "__main__":
    print(build_summary())
