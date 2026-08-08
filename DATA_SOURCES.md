# Data sources, provenance, and permitted use

## Source of record

Ontario Watershed Watch uses the Government of Ontario's **Provincial (Stream) Water Quality Monitoring Network (PWQMN)** open dataset.

- Dataset page: https://data.ontario.ca/dataset/provincial-stream-water-quality-monitoring-network
- Live CKAN package manifest: https://data.ontario.ca/api/3/action/package_show?id=provincial-stream-water-quality-monitoring-network
- Current English technical metadata: https://files.ontario.ca/moe_mapping/downloads/metadata/opendata/Prov_Water_Quality_Monitoring_Network%20_%28PWQMN%29_metadata_EN_2026.pdf
- Official network map: https://www.ontario.ca/page/map-provincial-stream-water-quality-monitoring-network

The package API is the manifest of record for ingestion. During the August 8, 2026 audit, the live package reported `metadata_modified` as `2026-08-07T16:37:38.031569`, while some indexed catalogue views still reflected an older resource layout.

## Measurement files in the audited snapshot

The full source audit used the twelve official measurement CSVs below. Row counts exclude the header.

| Period | Official file | Rows | Schema family |
|---|---|---:|---|
| 1964–1969 | [PWQMN_OpenData_1964-1969n.csv](https://files.ontario.ca/moe_mapping/downloads/2Water/PWQMN_historical/PWQMN_OpenData_1964-1969n.csv) | 358,015 | Legacy A |
| 1970–1975 | [PWQMN_OpenData_1970-1975n.csv](https://files.ontario.ca/moe_mapping/downloads/2Water/PWQMN_historical/PWQMN_OpenData_1970-1975n.csv) | 901,013 | Legacy A |
| 1976–1979 | [PWQMN_OpenData_1976-1979n.csv](https://files.ontario.ca/moe_mapping/downloads/2Water/PWQMN_historical/PWQMN_OpenData_1976-1979n.csv) | 885,297 | Legacy A |
| 1980–1984 | [PWQMN_OpenData_1980-1984n.csv](https://files.ontario.ca/moe_mapping/downloads/2Water/PWQMN_historical/PWQMN_OpenData_1980-1984n.csv) | 898,585 | Legacy A |
| 1985–1989 | [PWQMN_OpenData_1985-1989n.csv](https://files.ontario.ca/moe_mapping/downloads/2Water/PWQMN_historical/PWQMN_OpenData_1985-1989n.csv) | 835,733 | Legacy A |
| 1990–1994 | [PWQMN_OpenData_1990-1994n.csv](https://files.ontario.ca/moe_mapping/downloads/2Water/PWQMN_historical/PWQMN_OpenData_1990-1994n.csv) | 727,001 | Legacy A |
| 1995–1999 | [PWQMN_OpenData_1995-1999n.csv](https://files.ontario.ca/moe_mapping/downloads/2Water/PWQMN_historical/PWQMN_OpenData_1995-1999n.csv) | 493,138 | Legacy A |
| 2000–2009 | [PWQMN-2000_2009.csv](https://files.ontario.ca/moe_mapping/downloads/2Water/PWQMN/PWQMN-2000_2009.csv) | 972,717 | Legacy B |
| 2010–2018 | [PWQMN-2010_2018.csv](https://files.ontario.ca/moe_mapping/downloads/2Water/PWQMN/PWQMN-2010_2018.csv) | 948,153 | Legacy B |
| 2019–March 2021 | [PWQMN_2019-2021Marn.csv](https://files.ontario.ca/moe_mapping/downloads/2Water/PWQMN/PWQMN_2019-2021Marn.csv) | 148,753 | Legacy C |
| March 2021–2024 | [PWQMN_March2021-2024.csv](https://files.ontario.ca/moe_mapping/downloads/2Water/PWQMN/PWQMN_March2021-2024.csv) | 521,615 | Modern LIMS |
| 2025 | [PWQMN_2025.csv](https://files.ontario.ca/moe_mapping/downloads/2Water/PWQMN/PWQMN_2025.csv) | 120,441 | Modern LIMS |

The unusual `Marn` and trailing `n` filename forms are present in the live official URLs. They are not transcription errors in this repository.

## Dimensions and code lookups

| Resource | Official file | Use and limitations |
|---|---|---|
| Station coordinates | [PWQMN-Stations.csv](https://files.ontario.ca/moe_mapping/downloads/2Water/PWQMN/PWQMN-Stations.csv) | Current station names, status, history, latitude, and longitude. The audited file has 2,211 rows, one repeated station ID, and 14 rows missing latitude or longitude. It cannot resolve every historical measurement station. |
| Parameter crosswalk | [ANALYTE_PARM_LOOKUP_EN_2025.csv](https://files.ontario.ca/moe_mapping/downloads/2Water/PWQMN/ANALYTE_PARM_LOOKUP_EN_2025.csv) | Current mapping among analyte names, parameter codes, and descriptions. It is a partial crosswalk, not a complete dictionary for all historical and special-study analytes. |
| Analytical method codes | [METHOD_CODE_EN2025.xlsx](https://files.ontario.ca/moe_mapping/downloads/2Water/PWQMN/METHOD_CODE_EN2025.xlsx) | Method-code interpretation. Methods can change over time. |
| Remark and value-qualifier codes | [REMARK_VALUQUALIF_CODES_EN_2026.xlsx](https://files.ontario.ca/moe_mapping/downloads/2Water/PWQMN/REMARK_VALUQUALIF_CODES_EN_2026.xlsx) | Interpretation of result remarks and value qualifiers. |

## Schema history

### Legacy A: 1964–1999

Uses station, parameter code/description, year, date, time, result, unit, value qualifier, analytical method, and two remark-code fields. Historical station values commonly carry a leading apostrophe.

### Legacy B: 2000–2018

Uses a similar layout but only one remark-code column. Dates are generally compact `yyyyMMdd`; the 2010–2018 file includes a UTF-8 byte-order mark.

### Legacy C: 2019–March 2021

Returns to two remark-code fields and generally uses ISO-formatted dates.

### Modern LIMS: March 2021 onward

Uses collection site, analyte, collection date/time, laboratory work order and sample IDs, result, units, result call, detection limit, method, value qualifier, and remark code. The 2021–2024 header spells the field `Lab Workoder ID`; 2025 spells it `Lab Workorder ID`.

The modern files require a Western single-byte encoding such as Windows-1252/Latin-1. Reading them as UTF-8 can corrupt the microgram symbol in `µg/L`.

## Reproducible ingestion contract

1. Query the live CKAN package API at refresh time.
2. Record package modification time and every resource ID, name, URL, declared hash, retrieval time, byte size, and locally computed SHA-256.
3. Download the direct files, not the catalogue preview/DataStore API; the CKAN metadata reports that the DataStore does not contain every source record.
4. Land the original bytes under an immutable directory keyed by the CKAN package modification value.
5. Read each schema family as strings with an explicit schema and correct encoding.
6. Preserve original fields and add normalized fields plus row-level lineage.
7. Compare row counts, schemas, date ranges, and quality metrics with the previous snapshot before promotion.
8. Never overwrite an earlier official snapshot.

## Source-specific interpretation caveats

The current Ontario technical metadata documents several limitations that directly affect this project:

- Some discontinued historical station locations cannot be verified.
- Field observations are not subject to the ministry laboratory QA/QC protocol and must be labelled separately.
- Analytical methods changed over time; cross-method trend comparisons require judgment.
- Historical records may contain transcription errors or missing methods, limits, qualifiers, and remarks.
- Ontario corrected erroneous decimal placement in a small share of older files, but warns that occasional historical errors may remain.
- Phosphorus and nitrogen forms have analyte-specific reporting conventions; units cannot be collapsed without chemistry-aware rules.
- Negative metals results can reflect analytical uncertainty near zero and must not be naively clamped without preserving the source result and qualifier.
- Source date-range metadata can be stale or inconsistent; observed collection dates and the actual file contents take precedence for audit reporting.

PWQMN is a measurement dataset. It does not, by itself, define a universal water-safety classification or provide all regulatory objectives needed for a compliance decision.

## Licence and attribution

The source dataset is licensed under the [Open Government Licence - Ontario, version 1.0](https://www.ontario.ca/page/open-government-licence-ontario).

Required project attribution:

> Contains information licensed under the Open Government Licence - Ontario.  
> Source: Ontario Ministry of the Environment, Conservation and Parks, Provincial (Stream) Water Quality Monitoring Network (PWQMN).

This independent portfolio project is not affiliated with or endorsed by the Government of Ontario. Ontario names, crests, logos, and official symbols must not be used in a way that suggests endorsement.

The repository's MIT licence applies to original project code, not to ownership of the source information.
