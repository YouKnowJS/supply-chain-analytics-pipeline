# Portfolio Case Study Copy

## Supply Chain Analytics Pipeline

**Category:** Analytics Engineering / Supply Chain Data

**Summary:** An end-to-end analytics pipeline that transforms synthetic high-volume fulfillment data into modeled warehouse tables, SKU demand classifications, replenishment priorities, KPI reporting, and an AI-assisted operational summary.

### Problem
High-volume fulfillment teams need to decide where replenishment labor creates the most value. Treating all SKUs equally can waste labor on low-demand inventory while fast-moving pick faces approach stockout risk.

### Solution
Built a reproducible Python + SQL pipeline around synthetic data representing 30,000+ SKUs and approximately 35,000 outbound order lines per day. Raw operational extracts are staged into SQLite, modeled into dimensions and facts, and transformed into demand and replenishment marts.

### Demand Classification Model
Developed explainable SKU segmentation logic using outbound demand over time to distinguish no-demand, low-, medium-, and high-demand inventory. The output feeds replenishment prioritization so low-demand SKUs can be deprioritized when operational capacity is constrained.

### Architecture
1. Synthetic WMS / ERP-style raw extracts
2. Python data generation and pipeline orchestration
3. SQL staging and type normalization
4. Dimensional modeling (`dim_sku`, `fct_orders`, `fct_inventory_snapshot`)
5. Demand classification mart
6. Inventory coverage and replenishment priority mart
7. KPI layer
8. Streamlit dashboard
9. Optional AI-assisted KPI summarization

### Technical Tradeoffs
SQLite keeps the project fully reproducible on a laptop with zero database setup while still demonstrating warehouse modeling concepts. A production version could move the same logical model to Snowflake, BigQuery, Redshift, or a lakehouse and add orchestration such as Airflow.

The AI layer is intentionally separated from operational decision logic: deterministic SQL determines classifications and priorities; the LLM only summarizes outputs.

### Results Demonstrated
- Models 30,000+ SKUs
- Generates approximately 35,000 outbound order lines per day
- Identifies low/no-demand inventory through explainable classification rules
- Produces priority replenishment work queues using demand and inventory coverage
- Includes automated data-quality tests and a dashboard for operational review

### Tech Stack
Python · SQL · SQLite · pandas · Streamlit · Plotly · pytest · OpenAI API (optional)

### Privacy
All data in this project is synthetic. No confidential company, customer, SKU, order, or warehouse data is used.
