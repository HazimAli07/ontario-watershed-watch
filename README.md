# Ontario Watershed Watch

An end-to-end public-sector data engineering and environmental analytics project that turns more than six decades of official Ontario stream-water measurements into an auditable lakehouse, station-level trend views, anomaly investigation signals, and a transparent data-quality observatory.

> **Portfolio focus:** data engineering + analytics, with environmental decision support grounded in authoritative Government of Ontario open data.

> **Evidence status:** the figures below were reproduced by the repository pipeline on August 8, 2026 against the official 1964–2025 CSV snapshot. Machine-readable evidence is published in [`data/gold/quality_report.json`](data/gold/quality_report.json) and [`data/gold/verified_highlights.json`](data/gold/verified_highlights.json). Databricks execution is reported separately from local verification.

## Explore the evidence

[Explore the live station atlas](https://hazimali07.github.io/ontario-watershed-watch/) to compare chloride, total phosphorus, nitrate + nitrite, and suspended solids. Search by stream name or station ID, inspect the underlying counts, and download the filtered station summaries.

Start with the [2025 chloride summaries](data/gold/core_analyte_summary.csv) and the [matched-station comparison](data/gold/balanced_site_change.csv). The matched comparison uses the same qualifying sites in both years. For coverage and exclusions, see the [quality report](data/gold/quality_report.json) and the [source manifest](data/gold/source_snapshot_manifest.json). The underlying measures and review signals support investigation. Regulatory classification is outside the scope of this analysis.

## Verified source snapshot

| Evidence | Verified result |
|---|---:|
| Measurement rows | 7,810,461 |
| Distinct normalized station IDs in measurements | 2,493 |
| Normalized analyte keys | 290 |
| Observed sample dates | June 10, 1964 – December 9, 2025 |
| Station IDs unmatched to the current coordinate lookup | 301 |
| Exact duplicate source rows removed from Silver | 5,185 |
| Silver measurement rows | 7,805,276 |
| Rows flagged below detection limits | 876,225 |

These are data-engineering counts, not environmental performance scores. Unmatched coordinates, duplicate-equivalent records, and below-detection-limit observations remain visible as quality states instead of being silently discarded.

## Core analytical coverage

| Signal | Quality-controlled rows | Distinct station IDs | Unit |
|---|---:|---:|---|
| Chloride | 270,048 | 2,279 | mg/L |
| Total phosphorus | 319,873 | 2,437 | mg/L |
| Nitrate + nitrite | 89,842 | 1,313 | mg/L |
| Suspended solids | 261,638 | 2,360 | mg/L |

The table reports available measurements, not compliance results. PWQMN does not provide a universal `safe` or `unsafe` label, and this project does not invent one.

## Verified analytical snapshot

- **2025 chloride:** 3,659 detected measurements across 448 stations; median **36.8 mg/L** and 95th percentile **267.1 mg/L**.
- **Balanced-site chloride profile:** median of station medians changed from **31.75 to 34.875 mg/L** between 2022 and 2025 across 396 common stations (**+9.8%**), requiring at least five numeric results per station-year and using half the detection limit for censored numeric results.
- **Balanced-site total phosphorus profile:** **24.45 to 13.05 µg/L** across 393 common stations (**−46.6%**) under the same eligibility and censoring policy.
- **Sediment–nutrient relationship:** 3,353 paired 2025 station-day events produced a log-scale phosphorus/suspended-solids correlation of **0.450**.
- **Review queue:** 414 daily 2025 values met the project’s conservative station-baseline deviation rule. These are investigation prompts, not regulatory exceedances.

The balanced-site changes are descriptive of this monitored sample. Weather, seasonality, laboratory methods, censoring and other contextual factors can affect comparisons; no causal or province-wide ecological claim is made.

## Why this project matters

Ontario's Provincial (Stream) Water Quality Monitoring Network has operated since 1964. Its public record is unusually rich, but using it responsibly requires more than loading a CSV: twelve measurement files span four schema families, historical and modern laboratory systems use different fields, station identifiers need careful preservation, analytical methods change over time, and many results are qualified or censored below detection limits.

Ontario Watershed Watch makes that complexity inspectable. It is designed to help a user ask:

1. Where and when has Ontario sampled streams?
2. How do chloride, nutrients, suspended solids, and other analytes vary by station and season?
3. Which observations deserve investigation relative to a station's own history?
4. How much confidence should a user place in a comparison, given coverage, methods, units, censoring, and coordinate quality?

## What the repository demonstrates

- Manifest-first ingestion from the live Ontario Data Catalogue package
- Immutable source snapshots with URLs, retrieval timestamps, sizes, and hashes
- Explicit PySpark handling for four historical and modern schema families
- Bronze, Silver, and Gold Delta modelling with row-level source lineage
- Preservation of raw results, units, methods, qualifiers, remarks, and detection limits
- Station and parameter enrichment through left joins that never hide unmatched facts
- Quality flags for parsing, coordinate coverage, duplicate equivalence, censoring, and suspicious values
- Station-year, monthly trend, network-coverage, and anomaly-investigation marts
- Databricks-ready notebook and dashboard SQL
- An interactive decision interface for maps, trends, signal exploration, and quality context

## Architecture

![Ontario Watershed Watch architecture](docs/architecture.svg)

### Bronze

The Bronze layer records the package manifest and lands the official files without rewriting their contents. Source period, schema family, URL, file hash, retrieval time, and row lineage stay attached to the data.

### Silver

Silver standardizes station IDs, dates, analyte identity, results, units, method and qualifier fields while preserving the corresponding raw values. It resolves the 2021–2024 `Lab Workoder ID` typo, reads modern files with the correct Western encoding, and left-enriches measurements with current station and parameter dimensions.

### Gold

Gold tables are small, dashboard-ready products for network coverage, station summaries, core-signal trends, and exploratory anomaly flags. Every view carries sample counts and quality context so a line or map marker is not separated from its evidence.

## Interactive explorers

The [public station atlas](https://hazimali07.github.io/ontario-watershed-watch/) loads the checked Gold exports directly in the browser. Its map shows the 2025 station summaries. The historical section shows annual sampling counts and a matched 2022–2025 comparison. Stations with unavailable coordinates remain searchable in the directory. The station colour scale uses the median and 90th percentile of site medians for the chosen analyte.

Regenerate the static exports with Natural Earth’s public-domain lake geometry and the checked-in Gold CSVs:

```bash
curl --fail --location https://raw.githubusercontent.com/nvkelso/natural-earth-vector/v5.1.2/geojson/ne_10m_lakes.geojson -o /tmp/ne_10m_lakes.geojson
python build_atlas.py /tmp/ne_10m_lakes.geojson
python -m http.server 8000 --directory docs
```

![Ontario Watershed Watch application preview](docs/app-preview.png)

The Streamlit interface combines a mapped 2025 station explorer, balanced-site long views, a focused winter-chloride story, a phosphorus/suspended-solids relationship view, and an explainable signal-and-quality panel.

## Run locally

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
PYTHONPATH=src python run_pipeline.py --download
streamlit run app.py
```

Run the automated checks:

```bash
PYTHONPATH=src pytest -q
```

The raw source snapshot and local DuckDB file are excluded from version control. Small Gold evidence outputs are included.

## Databricks assets

The Databricks notebook is [`notebooks/Ontario_Watershed_Watch_Databricks.ipynb`](notebooks/Ontario_Watershed_Watch_Databricks.ipynb). It is designed to use the current catalog, schema `portfolio`, and a Unity Catalog Volume named `ontario_watershed_watch_raw`.

Delta outputs:

- `portfolio.ontario_watershed_manifest_bronze`
- `portfolio.ontario_watershed_measurements_bronze`
- `portfolio.ontario_watershed_stations_bronze`
- `portfolio.ontario_watershed_parameters_bronze`
- `portfolio.ontario_watershed_measurements_silver`
- `portfolio.ontario_watershed_station_dimension_silver`
- `portfolio.ontario_watershed_parameter_dimension_silver`
- `portfolio.ontario_watershed_quality_gates`
- `portfolio.ontario_watershed_gold_annual_network`
- `portfolio.ontario_watershed_gold_station_summary`
- `portfolio.ontario_watershed_gold_core_trends`
- `portfolio.ontario_watershed_gold_anomaly_signals`

Use [`sql/dashboard_queries.sql`](sql/dashboard_queries.sql) for Databricks SQL views after the notebook completes successfully. Set the SQL editor to the catalog printed by the notebook before running the queries; the schema is `portfolio`. A synced Git folder is not evidence of execution—verify every table and quality output in the workspace before describing the project as live.

## Repository map

```text
app.py                         Interactive environmental intelligence interface
run_pipeline.py                Local reproducible pipeline entry point
src/                           Ingestion, normalization, quality, and Gold marts
notebooks/                     Databricks notebook
sql/                           Dashboard-ready Databricks SQL
data/gold/                     Small machine-readable evidence outputs
docs/                          Architecture and application previews
tests/                         Parsing, normalization, quality, and metric checks
CASE_STUDY.md                  Problem, approach, and decision value
DATA_SOURCES.md                Official sources, licence, and caveats
METHODOLOGY.md                 Signal definitions and interpretation guardrails
```

## Evidence boundaries

- This is an independent portfolio project, not an Ontario government product.
- An anomaly flag is an investigation prompt, not a violation, diagnosis, or safety finding.
- A mapped point reflects the current station lookup; some historical locations cannot be verified.
- Field measurements are distinguished from ministry laboratory results because their QA/QC context differs.
- Negative, qualified, and below-detection-limit results are retained and labelled rather than silently rewritten.
- Cross-year comparisons require attention to station coverage, units, analytical methods, censoring, and seasonality.
- Any future threshold layer must use a separate official objective or guideline matched by analyte, form, unit, method, place, and effective period.

See [`DATA_SOURCES.md`](DATA_SOURCES.md) for provenance and [`METHODOLOGY.md`](METHODOLOGY.md) for the analytical contract.

## Technology

Python · PySpark · Spark SQL · Delta Lake · Databricks · DuckDB · Streamlit · Plotly · pytest · GitHub Actions

## Data attribution

Contains information licensed under the [Open Government Licence - Ontario](https://www.ontario.ca/page/open-government-licence-ontario).

Source: Ontario Ministry of the Environment, Conservation and Parks, Provincial (Stream) Water Quality Monitoring Network (PWQMN).

## Author

**Hazim Ali** — Mechanical Engineer and Artificial Intelligence: Development and Applications student at Sheridan College, building reliable data pipelines, analytics products, and applied AI for real operating and public-sector problems.

Project code is released under the [MIT License](LICENSE). Source information remains subject to the Open Government Licence - Ontario and the limitations documented in [`DATA_SOURCES.md`](DATA_SOURCES.md).
