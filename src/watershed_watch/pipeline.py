from __future__ import annotations

import json
from pathlib import Path

import duckdb
import pandas as pd

from .config import CORE_ANALYTES, MEASUREMENT_SOURCES
from .ingestion import validate_source_dir


def _sql_list(paths: list[Path]) -> str:
    return "[" + ",".join(repr(str(path.resolve())) for path in paths) + "]"


def _export_csv(connection: duckdb.DuckDBPyConnection, query: str, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    connection.execute(
        f"COPY ({query}) TO {repr(str(path.resolve()))} (HEADER, DELIMITER ',')"
    )


def build_lakehouse(source_dir: Path, database_path: Path) -> duckdb.DuckDBPyConnection:
    """Build local Bronze views and quality-controlled Silver tables with DuckDB."""
    validate_source_dir(source_dir)
    database_path.parent.mkdir(parents=True, exist_ok=True)
    connection = duckdb.connect(str(database_path))
    connection.execute("PRAGMA threads=4")
    connection.execute("PRAGMA memory_limit='4GB'")

    old_paths = [
        source_dir / source.local_name
        for source in MEASUREMENT_SOURCES
        if source.schema_family.startswith("legacy")
    ]
    new_paths = [
        source_dir / source.local_name
        for source in MEASUREMENT_SOURCES
        if source.schema_family == "modern"
    ]

    connection.execute("DROP VIEW IF EXISTS bronze_legacy")
    connection.execute("DROP VIEW IF EXISTS bronze_modern")
    connection.execute(
        f"""
        CREATE VIEW bronze_legacy AS
        SELECT * FROM read_csv(
            {_sql_list(old_paths)}, header=true, all_varchar=true,
            union_by_name=true, encoding='utf-8', filename=true,
            null_padding=true, quote='"'
        )
        """
    )
    connection.execute(
        f"""
        CREATE VIEW bronze_modern AS
        SELECT * FROM read_csv(
            {_sql_list(new_paths)}, header=true, all_varchar=true,
            union_by_name=true, encoding='latin-1', filename=true,
            null_padding=true, quote='"'
        )
        """
    )

    connection.execute(
        """
        CREATE OR REPLACE TABLE source_dimension (
            local_name VARCHAR, source_period VARCHAR, source_url VARCHAR,
            schema_family VARCHAR, source_encoding VARCHAR
        )
        """
    )
    connection.executemany(
        "INSERT INTO source_dimension VALUES (?, ?, ?, ?, ?)",
        [
            (
                source.local_name,
                source.period,
                source.url,
                source.schema_family,
                source.encoding,
            )
            for source in MEASUREMENT_SOURCES
        ],
    )

    station_path = (source_dir / "stations.csv").resolve()
    lookup_path = (source_dir / "parameter_lookup.csv").resolve()
    connection.execute(
        f"""
        CREATE OR REPLACE TABLE station_dimension AS
        SELECT * EXCLUDE (station_rank)
        FROM (
            SELECT
                trim(STATION) AS station_id,
                trim(NAME) AS waterbody_name,
                trim(LOCATION) AS location_description,
                trim(STATUS) AS status,
                try_cast(FIRST_YR AS INTEGER) AS first_year,
                try_cast(LAST_YR AS INTEGER) AS last_year,
                try_cast(TOTAL_YRS AS INTEGER) AS total_years,
                try_cast(LATITUDE AS DOUBLE) AS latitude,
                try_cast(LONGITUDE AS DOUBLE) AS longitude,
                row_number() OVER (
                    PARTITION BY trim(STATION)
                    ORDER BY CASE WHEN trim(STATUS) = 'A' THEN 0 ELSE 1 END,
                             try_cast(LAST_YR AS INTEGER) DESC NULLS LAST,
                             CASE WHEN try_cast(LATITUDE AS DOUBLE) IS NOT NULL
                                    AND try_cast(LONGITUDE AS DOUBLE) IS NOT NULL
                                  THEN 0 ELSE 1 END,
                             trim(NAME), trim(LOCATION),
                             try_cast(LATITUDE AS DOUBLE), try_cast(LONGITUDE AS DOUBLE)
                ) AS station_rank
            FROM read_csv(
                {repr(str(station_path))}, header=true, all_varchar=true,
                encoding='utf-8', quote='"'
            )
        )
        WHERE station_rank = 1
        """
    )
    connection.execute(
        f"""
        CREATE OR REPLACE TABLE parameter_dimension AS
        SELECT analyte, parameter_code, parameter_description
        FROM (
            SELECT
                trim(ANALYTE) AS analyte,
                nullif(trim("PARAMETER CODE"), '') AS parameter_code,
                trim("PARAMETER DESCRIPTION") AS parameter_description,
                row_number() OVER (
                    PARTITION BY lower(trim(ANALYTE))
                    ORDER BY nullif(trim("PARAMETER CODE"), '') NULLS LAST
                ) AS parameter_rank
            FROM read_csv(
                {repr(str(lookup_path))}, header=true, all_varchar=true,
                encoding='utf-8', quote='"'
            )
        )
        WHERE parameter_rank = 1
        """
    )

    connection.execute(
        """
        CREATE OR REPLACE TABLE normalized_measurements AS
        WITH legacy AS (
            SELECT
                ltrim(trim(STATION), '''') AS station_id,
                upper(trim(PARM)) AS analyte_code,
                trim(PARM_DESCRIPTION) AS analyte_name,
                trim(PARM_DESCRIPTION) AS parameter_description,
                coalesce(
                    try_strptime(DATE_YYYYMMDD, '%Y%m%d')::DATE,
                    try_cast(DATE_YYYYMMDD AS DATE)
                ) AS sample_date,
                try_cast(YEAR AS INTEGER) AS sample_year,
                trim("TIME_HH:MM") AS sample_time,
                trim(FIELD_NO) AS sample_id,
                NULL::VARCHAR AS lab_workorder_id,
                trim(RESULT) AS result_raw,
                try_cast(replace(trim(RESULT), ',', '') AS DOUBLE) AS result_value_raw,
                trim(UNITS) AS unit_raw,
                CASE
                    WHEN upper(trim(UNITS)) IN ('MILLIGRAM PER LITER', 'MG/L') THEN 'mg/L'
                    WHEN upper(trim(UNITS)) IN ('MICROGRAM PER LITER', 'UG/L') THEN 'ug/L'
                    WHEN upper(trim(UNITS)) IN (
                        'MICRO SIEMENS PER CENTIMETER', 'US/CM', 'UMHO/CM', 'USIEM/CM'
                    ) THEN 'uS/cm'
                    WHEN upper(trim(UNITS)) = 'NO DIMENSION/SCALE' OR trim(UNITS) = ''
                        THEN 'unitless'
                    ELSE trim(UNITS)
                END AS unit_canonical_raw,
                NULL::VARCHAR AS result_call,
                NULL::DOUBLE AS detection_limit,
                trim(VALUQUALIFI) AS value_qualifier,
                trim(coalesce(REMARK_CODE, REMARK_CODE_1)) AS remark_code_1,
                trim(REMARK_CODE_2) AS remark_code_2,
                trim(ANALMETHOD) AS method_code,
                CASE
                    WHEN coalesce(VALUQUALIFI, '') LIKE '%<%'
                      OR coalesce(REMARK_CODE, '') LIKE '%<%'
                      OR coalesce(REMARK_CODE_1, '') LIKE '%<%'
                      OR coalesce(REMARK_CODE_2, '') LIKE '%<%'
                    THEN true ELSE false
                END AS below_detection_limit,
                CASE WHEN lower(trim(ANALMETHOD)) = 'field' THEN true ELSE false END
                    AS is_field_measurement,
                regexp_extract(filename, '[^/]+$') AS source_file,
                md5(to_json(struct_pack(
                    source_file := regexp_extract(filename, '[^/]+$'),
                    station := STATION, parameter_code := PARM,
                    parameter_description := PARM_DESCRIPTION, source_year := YEAR,
                    sample_date := DATE_YYYYMMDD, sample_time := "TIME_HH:MM",
                    field_number := FIELD_NO, remark_code := REMARK_CODE,
                    remark_code_1 := REMARK_CODE_1, remark_code_2 := REMARK_CODE_2,
                    result_value := RESULT, value_qualifier := VALUQUALIFI,
                    source_unit := UNITS, analytical_method := ANALMETHOD
                ))) AS source_row_hash
            FROM bronze_legacy
        ),
        modern AS (
            SELECT
                ltrim(trim(source."Collection Site"), '''') AS station_id,
                upper(coalesce(
                    lookup.parameter_code,
                    regexp_replace(trim(source."Analyte"), '[^A-Za-z0-9]+', '_', 'g')
                )) AS analyte_code,
                trim(source."Analyte") AS analyte_name,
                coalesce(lookup.parameter_description, trim(source."Analyte"))
                    AS parameter_description,
                try_cast(source."Collection Date" AS DATE) AS sample_date,
                try_cast(source."Year" AS INTEGER) AS sample_year,
                trim(source."Collection Time") AS sample_time,
                trim(source."Lab Sample ID") AS sample_id,
                trim(coalesce(source."Lab Workorder ID", source."Lab Workoder ID"))
                    AS lab_workorder_id,
                trim(source."Result") AS result_raw,
                try_cast(
                    regexp_replace(trim(source."Result"), '[^0-9eE+.-]', '', 'g')
                    AS DOUBLE
                ) AS result_value_raw,
                trim(source."Units") AS unit_raw,
                CASE
                    WHEN lower(trim(source."Units")) IN ('mg/l', 'mgl') THEN 'mg/L'
                    WHEN lower(trim(source."Units")) IN ('µg/l', 'ug/l') THEN 'ug/L'
                    WHEN lower(trim(source."Analyte")) IN ('conductivity', 'specific conductance')
                      AND lower(trim(source."Units")) IN ('s/cm', 'µs/cm', 'us/cm')
                        THEN 'uS/cm'
                    WHEN trim(source."Units") = '' THEN 'unitless'
                    ELSE trim(source."Units")
                END AS unit_canonical_raw,
                trim(source."Result Call") AS result_call,
                try_cast(source."Detection Limit" AS DOUBLE) AS detection_limit,
                trim(source."Value Qualifier") AS value_qualifier,
                trim(source."Remark Code") AS remark_code_1,
                NULL::VARCHAR AS remark_code_2,
                trim(source."Method") AS method_code,
                CASE
                    WHEN upper(coalesce(source."Result Call", '')) = 'BDL'
                      OR coalesce(source."Result", '') LIKE '<%'
                      OR coalesce(source."Value Qualifier", '') LIKE '%<%'
                    THEN true ELSE false
                END AS below_detection_limit,
                CASE WHEN lower(trim(source."Method")) = 'field' THEN true ELSE false END
                    AS is_field_measurement,
                regexp_extract(source.filename, '[^/]+$') AS source_file,
                md5(to_json(struct_pack(
                    source_file := regexp_extract(source.filename, '[^/]+$'),
                    source_year := source."Year",
                    collection_site := source."Collection Site",
                    analyte := source."Analyte",
                    collection_date := source."Collection Date",
                    collection_time := source."Collection Time",
                    workorder_id := source."Lab Workorder ID",
                    workoder_id := source."Lab Workoder ID",
                    lab_sample_id := source."Lab Sample ID",
                    result_value := source."Result", source_unit := source."Units",
                    result_call := source."Result Call",
                    detection_limit := source."Detection Limit",
                    analytical_method := source."Method",
                    value_qualifier := source."Value Qualifier",
                    remark_code := source."Remark Code"
                ))) AS source_row_hash
            FROM bronze_modern AS source
            LEFT JOIN parameter_dimension AS lookup
              ON lower(trim(source."Analyte")) = lower(lookup.analyte)
        ),
        combined AS (
            SELECT * FROM legacy
            UNION ALL BY NAME
            SELECT * FROM modern
        ),
        converted AS (
            SELECT
                * EXCLUDE (result_value_raw, unit_canonical_raw),
                CASE
                    WHEN analyte_code = 'PPUT' AND unit_canonical_raw = 'ug/L'
                        THEN result_value_raw / 1000.0
                    ELSE result_value_raw
                END AS result_value,
                CASE
                    WHEN analyte_code = 'PPUT' AND unit_canonical_raw = 'ug/L'
                        THEN 'mg/L'
                    ELSE unit_canonical_raw
                END AS unit,
                CASE
                    WHEN analyte_code = 'PPUT' AND unit_canonical_raw = 'ug/L' THEN
                        (CASE
                            WHEN below_detection_limit AND detection_limit IS NOT NULL
                                THEN detection_limit / 2.0
                            WHEN below_detection_limit AND result_value_raw IS NOT NULL
                                THEN result_value_raw / 2.0
                            ELSE result_value_raw
                        END) / 1000.0
                    WHEN below_detection_limit AND detection_limit IS NOT NULL
                        THEN detection_limit / 2.0
                    WHEN below_detection_limit AND result_value_raw IS NOT NULL
                        THEN result_value_raw / 2.0
                    ELSE result_value_raw
                END AS analysis_value
            FROM combined
        )
        SELECT
            converted.*,
            dimension.source_period,
            dimension.source_url,
            dimension.schema_family
        FROM converted
        LEFT JOIN source_dimension AS dimension
          ON converted.source_file = dimension.local_name
        """
    )

    connection.execute(
        """
        CREATE OR REPLACE TABLE silver_measurements AS
        SELECT * EXCLUDE (row_number)
        FROM (
            SELECT *, row_number() OVER (
                PARTITION BY source_row_hash ORDER BY source_file
            ) AS row_number
            FROM normalized_measurements
        )
        WHERE row_number = 1
        """
    )
    return connection


def publish_gold(
    connection: duckdb.DuckDBPyConnection,
    gold_dir: Path,
    snapshot_manifest_path: Path | None = None,
) -> dict[str, object]:
    gold_dir.mkdir(parents=True, exist_ok=True)
    core_codes = ", ".join(repr(code) for code in CORE_ANALYTES)

    raw_rows = connection.execute("SELECT count(*) FROM normalized_measurements").fetchone()[0]
    silver_rows = connection.execute("SELECT count(*) FROM silver_measurements").fetchone()[0]
    quality_row = connection.execute(
        """
        SELECT
            count(*) FILTER (WHERE result_value IS NOT NULL) AS numeric_rows,
            count(*) FILTER (WHERE below_detection_limit) AS bdl_rows,
            count(*) FILTER (WHERE sample_date IS NULL) AS invalid_dates,
            count(DISTINCT station_id) AS sampled_station_ids,
            count(DISTINCT analyte_code) AS analyte_codes,
            min(sample_date) AS start_date,
            max(sample_date) AS end_date,
            count(*) FILTER (WHERE station.station_id IS NULL) AS rows_without_coordinates,
            count(DISTINCT measurements.station_id)
                FILTER (WHERE station.station_id IS NULL) AS unmatched_station_ids
        FROM silver_measurements AS measurements
        LEFT JOIN station_dimension AS station USING (station_id)
        """
    ).fetchone()
    quality_columns = [column[0] for column in connection.description]
    quality = dict(zip(quality_columns, quality_row))
    station_metrics = connection.execute(
        """
        SELECT count(*) AS station_rows,
               count(*) FILTER (WHERE status = 'A') AS active_stations,
               count(*) FILTER (WHERE latitude IS NULL OR longitude IS NULL)
                   AS stations_without_coordinates
        FROM station_dimension
        """
    ).fetchone()
    quality.update(
        raw_rows=raw_rows,
        silver_rows=silver_rows,
        exact_duplicate_rows=raw_rows - silver_rows,
        registered_station_ids=station_metrics[0],
        active_station_ids=station_metrics[1],
        station_ids_without_coordinates=station_metrics[2],
        source_files=len(MEASUREMENT_SOURCES),
    )
    quality = {
        key: (value.isoformat() if hasattr(value, "isoformat") else value)
        for key, value in quality.items()
    }
    (gold_dir / "quality_report.json").write_text(
        json.dumps(quality, indent=2), encoding="utf-8"
    )

    _export_csv(
        connection,
        """
        SELECT sample_year AS year, count(*) AS measurements,
               count(DISTINCT station_id) AS sampled_stations,
               count(DISTINCT analyte_code) AS analytes,
               round(100.0 * count(*) FILTER (WHERE station.station_id IS NOT NULL)
                     / count(*), 2) AS coordinate_match_percent
        FROM silver_measurements AS measurements
        LEFT JOIN station_dimension AS station USING (station_id)
        GROUP BY sample_year ORDER BY sample_year
        """,
        gold_dir / "annual_network.csv",
    )

    _export_csv(
        connection,
        f"""
        SELECT analyte_code, any_value(analyte_name) AS source_analyte_name,
               unit, count(*) AS measurements,
               count(DISTINCT station_id) AS sampled_stations,
               min(sample_date) AS start_date, max(sample_date) AS end_date,
               median(result_value) FILTER (WHERE NOT below_detection_limit)
                   AS detected_median,
               quantile_cont(result_value, 0.95) FILTER (WHERE NOT below_detection_limit)
                   AS detected_p95,
               round(100.0 * count(*) FILTER (WHERE below_detection_limit) / count(*), 2)
                   AS bdl_percent
        FROM silver_measurements
        WHERE analyte_code IN ({core_codes}) AND unit = 'mg/L'
          AND result_value IS NOT NULL AND result_value >= 0
        GROUP BY analyte_code, unit ORDER BY measurements DESC
        """,
        gold_dir / "core_analyte_summary.csv",
    )

    core_annual_query = f"""
        WITH station_year AS (
            SELECT sample_year AS year, station_id, analyte_code,
                   median(analysis_value) AS station_median,
                   count(*) AS measurements,
                   count(*) FILTER (WHERE below_detection_limit) AS bdl_rows
            FROM silver_measurements
            WHERE analyte_code IN ({core_codes}) AND unit = 'mg/L'
              AND analysis_value IS NOT NULL AND analysis_value >= 0
            GROUP BY sample_year, station_id, analyte_code
        )
        SELECT year, analyte_code,
               median(station_median) AS median_of_station_medians,
               quantile_cont(station_median, 0.10) AS p10_station_median,
               quantile_cont(station_median, 0.90) AS p90_station_median,
               count(*) AS sampled_stations,
               sum(measurements) AS measurements,
               sum(bdl_rows) AS bdl_rows
        FROM station_year GROUP BY year, analyte_code
        ORDER BY year, analyte_code
    """
    _export_csv(connection, core_annual_query, gold_dir / "core_annual_trends.csv")

    latest_station_query = f"""
        SELECT measurements.station_id, station.waterbody_name,
               station.location_description, station.latitude, station.longitude,
               measurements.analyte_code,
               median(measurements.analysis_value) AS station_median,
               quantile_cont(measurements.analysis_value, 0.90) AS station_p90,
               count(*) AS measurements,
               count(*) FILTER (WHERE measurements.below_detection_limit) AS bdl_rows,
               max(measurements.sample_date) AS latest_sample_date,
               CASE WHEN station.station_id IS NULL THEN 'unmapped' ELSE 'mapped' END
                   AS coordinate_status
        FROM silver_measurements AS measurements
        LEFT JOIN station_dimension AS station USING (station_id)
        WHERE measurements.sample_year = 2025
          AND measurements.analyte_code IN ({core_codes})
          AND measurements.unit = 'mg/L'
          AND measurements.analysis_value IS NOT NULL
          AND measurements.analysis_value >= 0
        GROUP BY measurements.station_id, station.waterbody_name,
                 station.location_description, station.latitude, station.longitude,
                 measurements.analyte_code, coordinate_status
        ORDER BY measurements.analyte_code, station_median DESC
    """
    _export_csv(connection, latest_station_query, gold_dir / "latest_station_summary.csv")

    balanced_query = f"""
        WITH station_year AS (
            SELECT sample_year AS year, station_id, analyte_code,
                   median(analysis_value) AS station_median, count(*) AS sample_count
            FROM silver_measurements
            WHERE sample_year BETWEEN 2022 AND 2025
              AND analyte_code IN ({core_codes}) AND unit = 'mg/L'
              AND analysis_value IS NOT NULL AND analysis_value >= 0
            GROUP BY sample_year, station_id, analyte_code
        ), balanced AS (
            SELECT station_id, analyte_code
            FROM station_year GROUP BY station_id, analyte_code
            HAVING count(DISTINCT year) = 4 AND min(sample_count) >= 5
        )
        SELECT station_year.year, station_year.analyte_code,
               median(station_year.station_median) AS median_of_station_medians,
               count(*) AS common_stations
        FROM station_year
        INNER JOIN balanced USING (station_id, analyte_code)
        GROUP BY station_year.year, station_year.analyte_code
        ORDER BY station_year.analyte_code, station_year.year
    """
    _export_csv(connection, balanced_query, gold_dir / "balanced_site_trends.csv")

    balanced_change_query = f"""
        WITH trends AS ({balanced_query})
        SELECT analyte_code,
               max(common_stations) AS common_stations,
               max(CASE WHEN year = 2022 THEN median_of_station_medians END)
                   AS median_2022,
               max(CASE WHEN year = 2025 THEN median_of_station_medians END)
                   AS median_2025,
               round(100.0 * (
                   max(CASE WHEN year = 2025 THEN median_of_station_medians END)
                   - max(CASE WHEN year = 2022 THEN median_of_station_medians END)
               ) / nullif(max(CASE WHEN year = 2022 THEN median_of_station_medians END), 0), 1)
                   AS change_percent
        FROM trends GROUP BY analyte_code ORDER BY analyte_code
    """
    _export_csv(connection, balanced_change_query, gold_dir / "balanced_site_change.csv")

    _export_csv(
        connection,
        """
        SELECT measurements.station_id, station.waterbody_name,
               station.location_description, station.latitude, station.longitude,
               measurements.sample_date, extract(month FROM measurements.sample_date) AS month,
               measurements.result_value AS chloride_mg_l
        FROM silver_measurements AS measurements
        LEFT JOIN station_dimension AS station USING (station_id)
        WHERE measurements.sample_year = 2025
          AND measurements.analyte_code = 'CLIDUR'
          AND measurements.unit = 'mg/L'
          AND measurements.result_value IS NOT NULL
          AND NOT measurements.below_detection_limit
          AND measurements.result_value >= 0
        ORDER BY measurements.station_id, measurements.sample_date
        """,
        gold_dir / "latest_chloride_samples.csv",
    )

    anomaly_base_query = f"""
        WITH historical AS (
            SELECT station_id, analyte_code, result_value
            FROM silver_measurements
            WHERE sample_year BETWEEN 2022 AND 2024
              AND analyte_code IN ({core_codes}) AND unit = 'mg/L'
              AND result_value IS NOT NULL AND result_value >= 0
              AND NOT below_detection_limit
        ), baselines AS (
            SELECT station_id, analyte_code, median(result_value) AS baseline_median,
                   count(*) AS baseline_measurements
            FROM historical GROUP BY station_id, analyte_code HAVING count(*) >= 20
        ), deviations AS (
            SELECT historical.station_id, historical.analyte_code,
                   baselines.baseline_median, baselines.baseline_measurements,
                   median(abs(historical.result_value - baselines.baseline_median))
                       AS baseline_mad
            FROM historical INNER JOIN baselines USING (station_id, analyte_code)
            GROUP BY historical.station_id, historical.analyte_code,
                     baselines.baseline_median, baselines.baseline_measurements
        ), latest_daily AS (
            SELECT station_id, analyte_code, sample_date,
                   median(result_value) AS observed_value
            FROM silver_measurements
            WHERE sample_year = 2025 AND analyte_code IN ({core_codes})
              AND unit = 'mg/L' AND result_value IS NOT NULL
              AND result_value >= 0 AND NOT below_detection_limit
            GROUP BY station_id, analyte_code, sample_date
        ), scored AS (
            SELECT latest_daily.*, deviations.baseline_median,
                   deviations.baseline_mad, deviations.baseline_measurements,
                   0.67448975 * (latest_daily.observed_value - deviations.baseline_median)
                   / greatest(deviations.baseline_mad,
                       CASE latest_daily.analyte_code
                           WHEN 'CLIDUR' THEN 0.5 WHEN 'PPUT' THEN 0.005
                           WHEN 'NNOTUR' THEN 0.05 WHEN 'RSP' THEN 0.5 ELSE 0.001
                       END) AS robust_deviation_score
            FROM latest_daily INNER JOIN deviations USING (station_id, analyte_code)
        )
        SELECT scored.*, station.waterbody_name, station.location_description,
               station.latitude, station.longitude,
               CASE WHEN abs(robust_deviation_score) >= 5 THEN true ELSE false END
                   AS priority_signal
        FROM scored LEFT JOIN station_dimension AS station USING (station_id)
    """
    anomaly_export_query = f"""
        SELECT * FROM ({anomaly_base_query})
        ORDER BY abs(robust_deviation_score) DESC LIMIT 150
    """
    _export_csv(connection, anomaly_export_query, gold_dir / "anomaly_signals.csv")

    paired_query = """
        WITH phosphorus AS (
            SELECT station_id, sample_date, median(result_value) AS phosphorus_mg_l
            FROM silver_measurements
            WHERE sample_year = 2025 AND analyte_code = 'PPUT' AND unit = 'mg/L'
              AND result_value > 0 AND NOT below_detection_limit
            GROUP BY station_id, sample_date
        ), solids AS (
            SELECT station_id, sample_date, median(result_value) AS suspended_solids_mg_l
            FROM silver_measurements
            WHERE sample_year = 2025 AND analyte_code = 'RSP' AND unit = 'mg/L'
              AND result_value > 0 AND NOT below_detection_limit
            GROUP BY station_id, sample_date
        )
        SELECT phosphorus.station_id, station.waterbody_name,
               phosphorus.sample_date, phosphorus.phosphorus_mg_l,
               solids.suspended_solids_mg_l
        FROM phosphorus INNER JOIN solids USING (station_id, sample_date)
        LEFT JOIN station_dimension AS station USING (station_id)
        ORDER BY phosphorus.sample_date, phosphorus.station_id
    """
    _export_csv(connection, paired_query, gold_dir / "phosphorus_solids_pairs.csv")

    pairs = connection.execute(f"SELECT * FROM ({paired_query})").df()
    positive_pairs = pairs[
        (pairs["phosphorus_mg_l"] > 0) & (pairs["suspended_solids_mg_l"] > 0)
    ].copy()
    log_correlation = float(
        pd.Series(positive_pairs["phosphorus_mg_l"]).map("{:.12g}".format).astype(float)
        .apply(__import__("math").log10)
        .corr(
            pd.Series(positive_pairs["suspended_solids_mg_l"])
            .map("{:.12g}".format).astype(float).apply(__import__("math").log10)
        )
    )

    balanced_change = connection.execute(balanced_change_query).df()
    chloride_row = connection.execute(
        """
        SELECT count(*) AS measurements, count(DISTINCT station_id) AS stations,
               median(result_value) AS median_mg_l,
               quantile_cont(result_value, 0.95) AS p95_mg_l,
               max(result_value) AS max_mg_l
        FROM silver_measurements
        WHERE sample_year = 2025 AND analyte_code = 'CLIDUR' AND unit = 'mg/L'
          AND result_value IS NOT NULL AND NOT below_detection_limit
        """
    ).fetchone()
    phosphorus_row = connection.execute(
        """
        SELECT count(*) AS measurements, count(DISTINCT station_id) AS stations,
               1000 * median(result_value) AS median_ug_l,
               1000 * quantile_cont(result_value, 0.95) AS p95_ug_l
        FROM silver_measurements
        WHERE sample_year = 2025 AND analyte_code = 'PPUT' AND unit = 'mg/L'
          AND result_value IS NOT NULL AND NOT below_detection_limit
        """
    ).fetchone()
    latest_sites = connection.execute(
        """
        SELECT count(DISTINCT station_id),
               count(DISTINCT station_id) FILTER (WHERE station.station_id IS NOT NULL)
        FROM silver_measurements AS measurements
        LEFT JOIN station_dimension AS station USING (station_id)
        WHERE sample_year = 2025
        """
    ).fetchone()
    priority_count = connection.execute(
        f"SELECT count(*) FROM ({anomaly_base_query}) WHERE priority_signal"
    ).fetchone()[0]

    highlights = {
        "snapshot": quality,
        "latest_year": {
            "site_labels": latest_sites[0],
            "mapped_site_labels": latest_sites[1],
            "chloride": {
                "detected_measurements": chloride_row[0],
                "stations": chloride_row[1],
                "median_mg_l": round(chloride_row[2], 3),
                "p95_mg_l": round(chloride_row[3], 3),
                "maximum_mg_l": round(chloride_row[4], 3),
            },
            "total_phosphorus": {
                "detected_measurements": phosphorus_row[0],
                "stations": phosphorus_row[1],
                "median_ug_l": round(phosphorus_row[2], 3),
                "p95_ug_l": round(phosphorus_row[3], 3),
            },
            "phosphorus_solids_pairs": len(positive_pairs),
            "log10_phosphorus_solids_correlation": round(log_correlation, 3),
            "priority_anomaly_signals": priority_count,
        },
        "balanced_site_change": balanced_change.to_dict(orient="records"),
        "interpretation": (
            "All trends and anomaly scores are descriptive monitoring signals, not "
            "regulatory exceedances, safety classifications, or causal findings."
        ),
    }
    (gold_dir / "verified_highlights.json").write_text(
        json.dumps(highlights, indent=2), encoding="utf-8"
    )

    if snapshot_manifest_path and snapshot_manifest_path.exists():
        (gold_dir / "source_snapshot_manifest.json").write_text(
            snapshot_manifest_path.read_text(encoding="utf-8"), encoding="utf-8"
        )
    return highlights
