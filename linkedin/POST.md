# LinkedIn launch post

> **Publication note:** the metrics below are pipeline-verified in the repository Gold outputs. Confirm live Databricks execution separately and visually verify the GitHub preview before posting.

I wanted my next Ontario project to go beyond a clean dashboard and show what responsible public-sector data engineering really looks like.

I built **Ontario Watershed Watch**, an end-to-end environmental intelligence lakehouse using the Government of Ontario's Provincial (Stream) Water Quality Monitoring Network.

The verified source snapshot contains **7,810,461 measurements**, **2,493 normalized station IDs**, and **290 analyte keys**, with observations spanning **June 1964 to December 2025**.

I built:

- manifest-first ingestion from the live Ontario Data Catalogue package;
- immutable Bronze snapshots with file hashes and row-level lineage;
- PySpark normalization across four historical and modern schema families;
- Silver quality controls for station IDs, units, methods, qualifiers, detection limits, duplicates, and coordinate gaps;
- Gold marts for network coverage, station summaries, core trends, and anomaly investigation signals;
- a Databricks-ready notebook, dashboard SQL, automated checks, and an interactive environmental explorer.

The part I am most proud of is the evidence design. The project keeps coordinate-unmatched measurements visible, treats below-detection-limit observations as censored rather than zero, and labels anomalies as investigation prompts—not regulatory violations.

Verified findings:

- **Network:** 7.81M source rows became 7,805,276 quality-controlled Silver rows across 62 observed years.
- **Chloride:** 3,659 detected 2025 measurements across 448 stations had a median of 36.8 mg/L and a 95th percentile of 267.1 mg/L.
- **Balanced-site view:** requiring at least five numeric results per station-year, the median of chloride station medians changed +9.8% across 396 common stations from 2022 to 2025; total phosphorus changed −46.6% across 393 common stations. These are descriptive, not causal or compliance findings.
- **Data quality:** 5,185 exact duplicate rows were removed from analytical Silver, 876,225 BDL flags were retained, and 301 coordinate-unmatched station IDs stayed visible.

This project strengthened the portfolio story I want to tell: reliable data pipelines first, clear analytics second, and applied intelligence that stays honest about uncertainty.

https://github.com/HazimAli07/ontario-watershed-watch

#DataEngineering #Databricks #PySpark #EnvironmentalData #Ontario
