# Case study — Ontario Watershed Watch

## The question

How can more than sixty years of public Ontario stream-water measurements be transformed into a trustworthy environmental intelligence product without hiding the limitations of historical monitoring data?

## Why the problem is difficult

The official PWQMN collection is not one analysis-ready table. The current package contains twelve measurement CSVs covering 1964–2025, four schema families, a laboratory-system transition in March 2021, historical station identifiers with leading apostrophes and zeroes, a partial parameter crosswalk, and a coordinate file that cannot resolve every historical sampling location.

The values themselves also need context. Results may be below a detection limit, qualified, collected in the field, reported under different analytical methods, or expressed in analyte-specific units. Removing those details would produce a cleaner-looking dashboard at the cost of analytical honesty.

## My approach

I designed the project as an evidence-preserving lakehouse rather than a one-off notebook.

### 1. Resolve the live source manifest

The pipeline begins with the Ontario Data Catalogue CKAN package API because catalogue pages and resource metadata can lag behind the live files. Each snapshot records package modification time, resource identifiers, URLs, retrieval timestamps, sizes, and content hashes.

### 2. Preserve raw source evidence

All official inputs land unchanged in an immutable Bronze snapshot. The pipeline reads each schema family explicitly and attaches source period, schema generation, filename, and row lineage.

### 3. Normalize without erasing meaning

Silver standardizes station IDs, sample dates, analyte identity, numeric results, and units while retaining raw fields. It preserves leading zeroes, distinguishes detected and below-detection-limit observations, keeps field and laboratory context, and uses left joins so unmapped stations remain queryable.

### 4. Build evidence-aware analytical products

Gold tables support four complementary views:

- annual network coverage and continuity;
- station-level sampling and signal summaries;
- core analyte trends with counts, units, and censoring context;
- exploratory anomaly flags relative to a station's own observed history.

### 5. Expose uncertainty in the interface

The dashboard is designed around a map, longitudinal trend views, focused chloride and nutrient stories, and a data-quality observatory. Quality and lineage are product features, not footnotes.

## Verified scale

The full repository pipeline reproduced:

- 7,810,461 measurement rows;
- 2,493 distinct normalized station IDs;
- 290 normalized analyte keys;
- observations from June 10, 1964 through December 9, 2025;
- 301 measurement station IDs unmatched to the current coordinate lookup;
- 5,185 exact duplicate source rows removed from analytical Silver;
- 7,805,276 Silver measurement rows;
- 876,225 below-detection-limit flags.

These counts are published in `data/gold/quality_report.json`. Records with quality flags are retained in the normalized layer even when exact duplicates are excluded from analytical aggregates.

## Decision value

The finished product is intended to make five questions easier to investigate:

1. How has the monitoring network changed across years and regions?
2. Which stations have enough continuity for a defensible comparison?
3. Where do chloride and nutrient patterns show strong seasonal or longitudinal structure?
4. Which observations are unusual relative to a station's own history and deserve review?
5. Which apparent findings are sensitive to coordinate gaps, below-detection-limit handling, methods, units, or changing station coverage?

This is useful for portfolio-scale environmental exploration, data-quality review, and reproducible public-data analysis. It is not a replacement for laboratory review, watershed science, regulatory assessment, or site-specific investigation.

## Final verified findings

- **Network:** the source snapshot contains 7,810,461 records across 2,493 sampled station IDs and 62 observed years; 301 station IDs do not match the current coordinate dimension and remain visible.
- **Chloride:** 3,659 detected 2025 measurements across 448 stations had a median of 36.8 mg/L and a 95th percentile of 267.1 mg/L.
- **Balanced-site profile:** with at least five numeric results per station-year and half-detection-limit handling, the median of chloride station medians changed by +9.8% across 396 common stations from 2022 to 2025; total phosphorus changed by −46.6% across 393 common stations.
- **Sediment–nutrient relationship:** 3,353 paired 2025 station-day events produced a log-scale phosphorus/suspended-solids correlation of 0.450.
- **Data quality:** Silver removes 5,185 exact duplicate rows, retains 876,225 BDL flags, and reports zero invalid parsed dates.

These are descriptive patterns in the monitored sample, not safety, compliance, causation, or province-wide ecological conclusions.

## What this demonstrates

- Public-data source auditing and reproducible ingestion
- PySpark schema harmonization across six decades
- Bronze/Silver/Gold lakehouse modelling
- Data-quality engineering with quarantines and explicit join status
- Censoring-aware descriptive analytics
- Interactive environmental data storytelling
- Clear separation between measured evidence and interpretation

## What I would add next

- Official Ontario watershed or subwatershed boundary layers for defensible spatial roll-ups
- Precipitation, temperature, streamflow, and land-use context from authoritative sources
- Method-aware change-point analysis for long historical series
- Scheduled Databricks Workflows with freshness and schema-drift alerts
- A separately sourced, versioned guideline layer for carefully scoped comparisons
- Review with a water-quality specialist before any public policy interpretation
