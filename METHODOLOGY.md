# Methodology and signal contract

## Purpose

Ontario Watershed Watch is a descriptive environmental analytics product and data-engineering case study. It organizes public measurements into transparent signals for exploration while keeping source lineage, data quality, censoring, methods, and coverage visible.

It does **not** classify water as safe or unsafe, determine regulatory compliance, diagnose a source of pollution, or infer causation from an observational time series.

## Analytical unit

The canonical Silver fact represents one reported analyte result associated with a normalized station ID and sample date/time, plus its source context.

Core fields include:

- raw and normalized station identifier;
- raw parameter code and description or modern analyte name;
- canonical analyte key where a defensible crosswalk exists;
- sample date, sample time, and reported year;
- raw result and parsed numeric result;
- raw and normalized unit;
- detected/below-detection-limit state and detection limit;
- analytical method, field/laboratory indicator, qualifiers, and remarks;
- source period, schema family, file, snapshot, and row hash;
- coordinate and parameter match status;
- parsing, duplication, and review flags.

No raw field is discarded merely because a normalized equivalent exists.

## Ingestion and normalization

### Manifest-first snapshots

Every run resolves the current CKAN manifest, downloads the official resources, computes file hashes, and writes an immutable Bronze snapshot. A refresh is promoted only after its schema and quality profile are compared with the previous snapshot.

### Four schema families

Legacy A, Legacy B, Legacy C, and Modern LIMS files are read separately using explicit string schemas. The pipeline handles different date formats, one-versus-two remark fields, the 2021–2024 work-order header typo, and the modern Western encoding before unioning canonical fields.

### Station identifiers

Station IDs remain strings. Normalization removes surrounding whitespace and one source-formatting apostrophe while preserving leading zeroes. Values are never coerced to integers. Coordinate enrichment is a left join, and unmatched records receive an explicit `coordinate_match_status`.

### Analyte identity

The current parameter lookup is treated as a partial dimension. Raw legacy codes and descriptions and modern analyte names remain available when a crosswalk is missing or ambiguous. A normalized name/code pair is not presented as chemically equivalent unless the mapping rule is documented.

### Results and units

Numeric parsing never replaces the original result. Values are grouped only within compatible analyte and unit definitions. Analyte-aware conversions, if used, are explicit and tested; otherwise, separate units remain separate series.

Qualified and negative source results are retained in Bronze and Silver. Analytical Gold views apply documented eligibility rules—such as excluding negative values from the four core concentration summaries—without rewriting the source values.

## Duplicate handling

Two concepts remain separate:

1. **Exact source-field duplicates** — rows with identical parsed source fields within the same source file can be removed from analytical aggregates after their count and lineage are recorded.
2. **Duplicate-equivalent normalized rows** — records that collapse to the same canonical analytical key are flagged for review. They are not automatically deleted because source method, qualifier, work-order, or historical context may explain the apparent repetition.

The verified pipeline identified 5,185 exact duplicate source-row hashes and excluded them from analytical Silver, leaving 7,805,276 rows. The normalized layer and quality report preserve the duplicate count and lineage.

## Below-detection-limit observations

Below-detection-limit (BDL) data are censored observations, not measured zeroes.

The project supports clearly labelled views:

- **Detected only:** uses numeric detected results and reports excluded BDL count/share.
- **Half detection limit sensitivity:** substitutes one-half of a valid detection limit only for a sensitivity comparison.
- **Coverage view:** counts detected and BDL observations without calculating a concentration summary.

Rows marked BDL without a usable result or detection limit remain in coverage counts and are not coerced to zero. The chosen policy is displayed beside every trend or comparison.

## Field and laboratory context

Field observations and laboratory results are not merged as if they share one QA/QC process. The pipeline retains a field/laboratory flag and method code.

The current Gold analytics do not attempt to pair field and laboratory rows. Any future pairing logic would require a separately tested station/date/work-order contract and explicit handling of ambiguous matches.

## Gold signal definitions

### Annual network coverage

For each year, the published local Gold table reports measurement count, distinct normalized station IDs, distinct analyte keys, and coordinate-match percentage. Detailed BDL and source-manifest evidence remain available in the other Gold artifacts. This is a network-observation view, not a water-quality score.

### Station summary

The local 2025 station–analyte summary reports latest sample date, measurement and BDL counts, median and 90th-percentile analysis values, and current coordinate status. The Databricks station summary is an all-history station-level table with first/last dates, observed years and parameters, numeric/quarantined counts, and review-signal counts. The interface exposes its minimum-sample filter.

### Core trends

Primary portfolio signals are chloride, total phosphorus, nitrate + nitrite, and suspended solids. A valid trend series must state:

- canonical analyte definition and compatible unit;
- station eligibility and minimum observations;
- date aggregation level;
- detected-only or BDL sensitivity policy;
- participating-station count in every period;
- field/laboratory and method scope;
- whether the station set is fixed or changes over time.

For province-wide comparison, prefer a balanced panel: calculate a per-station-period summary first, then summarize across stations that meet the eligibility rule in every compared period. This reduces, but does not eliminate, bias from a changing monitoring network.

### Seasonal chloride view

Aggregate compatible chloride measurements by station, year, and month. Display sample counts and BDL context. A winter concentration pattern can be described as seasonal structure; attributing it to road salt requires corroborating evidence and should be phrased as a hypothesis, not a proven cause.

### Exploratory anomaly signal

An anomaly is calculated within a station–analyte–unit series only after a stated minimum sample count. The current exploratory design compares each detected 2025 daily station value with its detected 2022–2024 station–analyte baseline:

```text
robust_score = 0.67448975 × (value - station_baseline_median)
               / max(station_baseline_MAD, analyte_specific_floor)
```

The baseline requires at least 20 detected measurements. A daily value with `abs(robust_score) >= 5` receives a priority flag, direction, and station/date baseline context. The analyte-specific scale floor prevents a near-zero MAD from generating an unstable score. A flag is an investigation prompt—not a regulatory exceedance, ecological diagnosis, or proof of bad source data.

## Quality gates

A snapshot is checked through machine-readable evidence and automated tests covering:

- expected columns for every schema family;
- parsed-date validity and observed date bounds;
- station-ID preservation, including leading zeroes;
- result numeric-cast failures;
- exact source-field duplicate counts;
- coordinate latitude/longitude ranges and match status;
- field/laboratory classification;
- BDL parsing and analyte-aware unit conversion;
- machine-readable metric output and automated test reconciliation.

The Databricks notebook adds explicit manifest, row-count, lookup, parse, duplicate, and coordinate quality gates before publishing its Gold tables. Warnings remain visible; structural failures stop that notebook run.

## Verified pipeline evidence

| Measure | Audited value | Publication state |
|---|---:|---|
| Measurement rows | 7,810,461 | `quality_report.json` |
| Silver rows | 7,805,276 | `quality_report.json` |
| Normalized station IDs | 2,493 | `quality_report.json` |
| Normalized analyte keys | 290 | `quality_report.json` |
| Exact duplicate rows | 5,185 | `quality_report.json` |
| BDL flags | 876,225 | `quality_report.json` |
| Station IDs unmatched to current coordinates | 301 | `quality_report.json` |
| 2025 priority anomaly signals | 414 | `verified_highlights.json` |

## Interpretation rules

- Describe concentrations and observed patterns, not overall water safety.
- Use `associated with` or `consistent with` when causation is unsupported.
- Do not compare values with incompatible units, analyte forms, or methods.
- Do not hide a finding's station count, time window, or BDL treatment.
- Do not call an anomaly a violation.
- Do not treat a missing coordinate as a missing measurement.
- Do not interpret network-wide change without checking station-composition effects.
- Retain enough lineage to locate every published metric in a Gold output and its source rows.

## Final publication checklist

Before copying any result to GitHub, LinkedIn, or a dashboard:

1. Record the source snapshot and package modification time.
2. Re-run the full pipeline and automated tests.
3. Reconcile source and Silver counts.
4. Export the result to a versioned machine-readable Gold artifact.
5. Verify the displayed dashboard value against that artifact.
6. State unit, sample count, station rule, dates, and BDL policy.
7. Review language against the interpretation rules above.
