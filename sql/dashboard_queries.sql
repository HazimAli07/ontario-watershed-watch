-- Ontario Watershed Watch: Databricks SQL dashboard queries
-- The notebook writes snapshot-partitioned Delta tables into the `portfolio` schema.
-- Set the SQL editor's catalog to the `catalog` value printed by notebook cell 0 before running.
-- Each query selects the newest available snapshot so annual refreshes do not double-count history.
-- These are descriptive monitoring analytics, not regulatory safe/unsafe classifications.

-- 1. Executive coverage KPI strip
WITH latest_snapshot AS (
  SELECT MAX(snapshot_id) AS snapshot_id
  FROM portfolio.ontario_watershed_gold_annual_network
),
annual_kpis AS (
  SELECT
    MIN(a.first_sample_date) AS first_sample_date,
    MAX(a.last_sample_date) AS latest_sample_date,
    SUM(a.measurement_rows) AS measurement_rows,
    SUM(a.unmapped_coordinate_rows) AS unmapped_measurement_rows
  FROM portfolio.ontario_watershed_gold_annual_network AS a
  INNER JOIN latest_snapshot AS s USING (snapshot_id)
),
station_kpis AS (
  SELECT
    COUNT(DISTINCT st.station_id) AS observed_station_ids,
    SUM(CASE WHEN st.coordinate_match_status = 'mapped' THEN 1 ELSE 0 END) AS mapped_station_ids
  FROM portfolio.ontario_watershed_gold_station_summary AS st
  INNER JOIN latest_snapshot AS s USING (snapshot_id)
)
SELECT
  annual_kpis.first_sample_date,
  annual_kpis.latest_sample_date,
  annual_kpis.measurement_rows,
  station_kpis.observed_station_ids,
  station_kpis.mapped_station_ids,
  ROUND(100.0 * annual_kpis.unmapped_measurement_rows / NULLIF(annual_kpis.measurement_rows, 0), 2)
    AS unmapped_measurement_percent
FROM annual_kpis
CROSS JOIN station_kpis;

-- 2. Longitudinal network coverage (line chart)
WITH latest_snapshot AS (
  SELECT MAX(snapshot_id) AS snapshot_id
  FROM portfolio.ontario_watershed_gold_annual_network
)
SELECT
  sample_year,
  measurement_rows,
  monitored_stations,
  observed_parameters,
  ROUND(100.0 * mapped_row_rate, 2) AS mapped_row_percent,
  ROUND(100.0 * parameter_lookup_match_rate, 2) AS parameter_lookup_match_percent,
  quarantined_rows
FROM portfolio.ontario_watershed_gold_annual_network
INNER JOIN latest_snapshot USING (snapshot_id)
ORDER BY sample_year;

-- 3. Chloride network trend (monthly median with observed distribution band)
WITH latest_snapshot AS (
  SELECT MAX(snapshot_id) AS snapshot_id
  FROM portfolio.ontario_watershed_gold_core_trends
)
SELECT
  month_start,
  units_normalized,
  monitored_stations,
  measurement_rows,
  ROUND(network_median, 4) AS network_median,
  ROUND(network_p10, 4) AS network_p10,
  ROUND(network_p90, 4) AS network_p90,
  below_detection_limit_rows
FROM portfolio.ontario_watershed_gold_core_trends
INNER JOIN latest_snapshot USING (snapshot_id)
WHERE core_metric = 'Chloride'
  AND units_normalized = 'mg/L'
ORDER BY month_start;

-- 4. Nutrient trends (small multiples by metric; keep each unit separate)
WITH latest_snapshot AS (
  SELECT MAX(snapshot_id) AS snapshot_id
  FROM portfolio.ontario_watershed_gold_core_trends
)
SELECT
  month_start,
  core_metric,
  units_normalized,
  monitored_stations,
  measurement_rows,
  ROUND(network_median, 6) AS network_median,
  ROUND(network_p10, 6) AS network_p10,
  ROUND(network_p90, 6) AS network_p90
FROM portfolio.ontario_watershed_gold_core_trends
INNER JOIN latest_snapshot USING (snapshot_id)
WHERE core_metric IN ('Total phosphorus', 'Nitrate + nitrite')
ORDER BY core_metric, units_normalized, month_start;

-- 5. Robust station-baseline review queue
-- A signal is a 2025 station-day deviation from a 2022–2024 baseline, not an
-- environmental or regulatory exceedance.
WITH latest_snapshot AS (
  SELECT MAX(snapshot_id) AS snapshot_id
  FROM portfolio.ontario_watershed_gold_anomaly_signals
)
SELECT
  sample_date,
  station_id,
  station_name,
  core_metric,
  units_normalized,
  ROUND(observed_value, 6) AS observed_value,
  ROUND(baseline_median, 6) AS baseline_median,
  ROUND(baseline_mad, 6) AS baseline_mad,
  ROUND(robust_deviation_score, 2) AS robust_deviation_score,
  signal_status,
  baseline_measurements,
  daily_observations,
  latitude,
  longitude,
  method_note
FROM portfolio.ontario_watershed_gold_anomaly_signals
INNER JOIN latest_snapshot USING (snapshot_id)
WHERE priority_signal = TRUE
ORDER BY sample_date DESC, ABS(robust_deviation_score) DESC
LIMIT 250;

-- 6. Mapped station explorer
WITH latest_snapshot AS (
  SELECT MAX(snapshot_id) AS snapshot_id
  FROM portfolio.ontario_watershed_gold_station_summary
)
SELECT
  station_id,
  station_name,
  station_location,
  station_status,
  latitude,
  longitude,
  first_observed_date,
  last_observed_date,
  observed_years,
  observed_parameters,
  measurement_rows,
  priority_signal_days,
  latest_signal_date
FROM portfolio.ontario_watershed_gold_station_summary
INNER JOIN latest_snapshot USING (snapshot_id)
WHERE coordinate_match_status = 'mapped'
ORDER BY measurement_rows DESC;

-- 7. Quality and lineage panel
WITH latest_snapshot AS (
  SELECT MAX(snapshot_id) AS snapshot_id
  FROM portfolio.ontario_watershed_quality_gates
)
SELECT
  status,
  severity,
  check_name,
  observed,
  expected_or_rule,
  note,
  checked_at_utc
FROM portfolio.ontario_watershed_quality_gates
INNER JOIN latest_snapshot USING (snapshot_id)
ORDER BY
  CASE status WHEN 'FAIL' THEN 1 WHEN 'WARN' THEN 2 ELSE 3 END,
  check_name;

-- 8. Source manifest and reproducibility table
WITH latest_snapshot AS (
  SELECT MAX(snapshot_id) AS snapshot_id
  FROM portfolio.ontario_watershed_manifest_bronze
)
SELECT
  source_period,
  role,
  resource_id,
  schema_family,
  source_url,
  download_bytes,
  download_sha256,
  ckan_hash,
  package_metadata_modified,
  retrieved_at_utc,
  header_matches_audit
FROM portfolio.ontario_watershed_manifest_bronze
INNER JOIN latest_snapshot USING (snapshot_id)
ORDER BY role, source_period;
