# Supply Chain Analytics Pipeline

A portfolio analytics-engineering project that simulates a high-volume supply-chain environment and transforms synthetic order and inventory data into structured analytics datasets, replenishment insights, KPI marts, dashboards, and AI-assisted operational summaries.

> **This project uses entirely synthetic data and does not contain proprietary or confidential company information.** It is an independent technical portfolio project inspired by common supply-chain analysis problems. It does not represent a system or technology stack used by any employer.

## Problem

Raw operational extracts are difficult to analyze consistently without repeatable transformations, standardized metrics, and clear analytical models. Replenishment teams also need to distinguish low-demand inventory from fast-moving SKUs so limited labor can be directed toward the highest operational risk.

This project creates a reproducible local environment for exploring those problems without using real company, customer, order, warehouse, or SKU data.

## Architecture

```mermaid
flowchart TD
    A[Synthetic Data Generator] --> B[Raw Orders / Inventory]
    B --> C[Python ETL]
    C --> D[SQLite Staging]
    D --> E[Dimensions + Facts]
    E --> F[Analytics / KPI Marts]
    F --> G[Demand Classification]
    F --> H[Replenishment Logic]
    G --> I[Streamlit Dashboard]
    H --> I
    I --> J[AI-Assisted Summary]
    F --> K[Automated Data Quality Tests]
```

The LLM integration is optional and limited to summarizing modeled KPIs. Deterministic SQL retains authority over demand classes, replenishment priorities, and suggested quantities.

## Tech Stack

- Python and pandas for synthetic data generation, source cleanup, and orchestration
- SQL and SQLite for staging, dimensional modeling, analytical marts, and KPI views
- Streamlit and Plotly for operational exploration and visualization
- pytest for automated data-quality validation
- OpenAI API as an optional KPI-summary layer

No Spark, Kafka, Airflow, cloud warehouse, or production forecasting system is implemented or claimed.

## Data Model

| Model | Grain | Purpose |
| --- | --- | --- |
| `dim_sku` | One row per synthetic SKU | Category, unit cost, case pack, and pick capacity |
| `fct_orders` | One row per synthetic outbound order line | Timestamped SKU demand by warehouse |
| `fct_inventory_snapshot` | One SKU/warehouse snapshot per row | On-hand, reserved, available, and pick-face inventory |
| `mart_sku_demand` | One row per SKU | Demand totals, daily velocity, and rules-based class |
| `mart_replenishment_priorities` | One row per SKU | Coverage, pick-face risk, priority, and suggested quantity |
| `mart_kpis` | One aggregate row | Portfolio-scale operational KPIs |

## ETL Pipeline

1. `src/generate_data.py` creates reproducible synthetic SKU, order-line, and inventory extracts from a fixed seed.
2. `src/build_warehouse.py` lands the CSVs into source-shaped SQLite tables.
3. `sql/staging/01_staging.sql` normalizes types into an explicit staging layer.
4. SQL models build dimensions, facts, demand classifications, replenishment priorities, and KPIs.
5. `run_pipeline.py` provides a single entry point for the full-scale workflow and summary.

The warehouse database and generated CSVs are build artifacts. They are intentionally excluded from Git and recreated through the supplied scripts.

## Demand Classification

`mart_sku_demand` assigns transparent, rules-based classes using average daily outbound units across the observation window: `NO_DEMAND`, `LOW`, `MEDIUM`, and `HIGH`.

This is explainable threshold logic, not machine learning. The thresholds are centralized in SQL and can be adjusted as business definitions change.

## Replenishment Analytics

`mart_replenishment_priorities` combines demand class, available inventory, days of supply, and pick-face fill rate to produce `P1_CRITICAL`, `P2_HIGH`, `P3_NORMAL`, `HOLD`, or `DEPRIORITIZE`.

Low/no-demand inventory can be deprioritized, while faster-moving SKUs with limited coverage or underfilled pick faces rise in the work queue. Suggested quantities remain deterministic and auditable.

## KPI Layer

`mart_kpis` exposes a consistent aggregate layer for simulated SKU count, synthetic outbound order lines and average lines per day, outbound units, low/no-demand SKUs, and critical replenishment SKUs.

## Interactive Demo

The Streamlit UI is a thin interactive presentation layer over the same Python generation and SQLite modeling pipeline used by the CLI. It lets you choose a demo or portfolio-scale configuration, run the pipeline with visible status, and explore KPIs, demand classes, replenishment recommendations, warehouse performance, source-shaped facts, and analytics marts.

```bash
python -m pip install -r requirements.txt
streamlit run app.py
```

Click **Run Pipeline** to generate the three raw CSV extracts, atomically rebuild the SQLite warehouse, execute the existing SQL models, and refresh the dashboard. The portfolio-scale defaults create 30,000 SKUs and 490,000 outbound order lines; the Demo preset is faster for walkthroughs. The previous `streamlit run app/dashboard.py` command remains available as a compatibility entry point.

## AI-Assisted Summary

Without credentials, the project produces a deterministic local operational summary. If `OPENAI_API_KEY` is configured in a local `.env`, the optional AI layer converts the same KPI row into a concise narrative.

The AI layer does not classify SKUs, assign priorities, calculate quantities, or override operational logic.

## Data Quality Tests

The pytest suite verifies nonempty dimensions, positive quantities, valid and complete classifications, nonnegative replenishment output, referential integrity, populated marts, and KPI totals matching the fact-table grain.

If no warehouse exists, the suite generates a small deterministic fixture and builds one automatically.

## CLI Workflow

Python 3.11+ is recommended.

```bash
python -m venv .venv
```

Activate the environment:

```powershell
# Windows PowerShell
.venv\Scripts\Activate.ps1
```

```bash
# macOS/Linux
source .venv/bin/activate
```

Install dependencies and run a development-sized build:

```bash
python -m pip install -r requirements.txt
python src/generate_data.py --skus 5000 --days 5 --orders-per-day 5000 --seed 42
python src/build_warehouse.py
pytest -q
```

Run the intended portfolio-scale configuration:

```bash
python src/generate_data.py --skus 30000 --days 14 --orders-per-day 35000
python src/build_warehouse.py
pytest -q
```

`python run_pipeline.py` runs the underlying portfolio-scale Python pipeline directly and prints the optional AI/local summary. Streamlit is not required for any CLI pipeline operation.

The scale figures above are generated simulation parameters, not employer production metrics.

## Project Structure

```text
supply-chain-analytics-pipeline/
├── app.py                    # Interactive pipeline runner and dashboard
├── app/
│   └── dashboard.py         # Backward-compatible Streamlit entry point
├── data/
│   ├── raw/                 # Generated CSVs (ignored)
│   └── warehouse/           # Generated SQLite database (ignored)
├── docs/
│   └── portfolio-case-study.md
├── sql/
│   ├── staging/
│   │   └── 01_staging.sql
│   └── marts/
│       ├── 10_dimensions_facts.sql
│       ├── 20_sku_demand.sql
│       ├── 30_replenishment.sql
│       └── 40_kpis.sql
├── src/
│   ├── ai_summary.py
│   ├── build_warehouse.py
│   ├── dashboard_data.py
│   ├── pipeline.py
│   ├── config.py
│   └── generate_data.py
├── tests/
│   └── test_pipeline.py
├── .env.example
├── .gitignore
├── Makefile
├── requirements.txt
└── run_pipeline.py
```

## Future Improvements

- Parameterize classification and replenishment thresholds through configuration
- Add slowly changing dimensions and incremental fact loads
- Track multiple inventory snapshots for trend analysis
- Add stronger schema and freshness assertions
- Package the pipeline for scheduled execution
- Evaluate a cloud warehouse only after preserving the same reproducible local workflow

These are future directions, not currently implemented capabilities.
