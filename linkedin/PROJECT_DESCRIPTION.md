# LinkedIn project entry

> **Evidence note:** local metrics below are reproduced in machine-readable Gold outputs. Describe Databricks as executed only after the notebook completes successfully in the live workspace.

## Project name

Ontario Watershed Watch — Environmental Intelligence Lakehouse

## Description

Built an individual end-to-end data engineering and environmental analytics project using the Government of Ontario's Provincial (Stream) Water Quality Monitoring Network. The solution uses manifest-first ingestion, immutable source snapshots, explicit PySpark normalization across four historical and modern schema families, Bronze-Silver-Gold Delta modelling, data-quality gates, dashboard-ready SQL, and an interactive station-level explorer.

The verified official snapshot contains 7,810,461 measurements across 2,493 normalized station IDs and 290 analyte keys, spanning June 1964 through December 2025. I preserved methods, qualifiers, detection limits, raw units, and source lineage; removed 5,185 exact duplicate rows from analytical Silver; and kept 301 coordinate-unmatched station IDs visible instead of dropping their measurements.

The analytical layer focuses on chloride, total phosphorus, nitrate + nitrite, suspended solids, network continuity, seasonality, and transparent anomaly-investigation signals. In a balanced 396-station panel with at least five numeric results per station-year, the median of chloride station medians changed from 31.75 to 34.875 mg/L between 2022 and 2025 (+9.8%); this is descriptive, not a causal or compliance claim.

I also created a Databricks-ready notebook, Delta table design, Databricks SQL queries, automated quality checks, and a polished decision interface. The project treats anomalies as review prompts—not violations—and does not invent a universal safe/unsafe label.

Tools: Python, PySpark, Spark SQL, Delta Lake, Databricks, DuckDB, Streamlit, Plotly, pytest, GitHub Actions.

Repository: https://github.com/HazimAli07/ontario-watershed-watch

## Recommended LinkedIn skills

1. Data Engineering
2. Databricks Products
3. Apache Spark
4. SQL
5. Data Visualization
