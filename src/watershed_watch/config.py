from __future__ import annotations

from dataclasses import dataclass


CKAN_PACKAGE_URL = (
    "https://data.ontario.ca/api/3/action/package_show"
    "?id=provincial-stream-water-quality-monitoring-network"
)
DATASET_PAGE = (
    "https://data.ontario.ca/dataset/"
    "provincial-stream-water-quality-monitoring-network"
)
LICENCE_URL = "https://www.ontario.ca/page/open-government-licence-ontario"


@dataclass(frozen=True)
class Source:
    period: str
    local_name: str
    url: str
    schema_family: str
    encoding: str


MEASUREMENT_SOURCES = (
    Source("1964-1969", "Data_1964_-_1969.csv", "https://files.ontario.ca/moe_mapping/downloads/2Water/PWQMN_historical/PWQMN_OpenData_1964-1969n.csv", "legacy_a", "utf-8"),
    Source("1970-1975", "Data_1970_-_1975.csv", "https://files.ontario.ca/moe_mapping/downloads/2Water/PWQMN_historical/PWQMN_OpenData_1970-1975n.csv", "legacy_a", "utf-8"),
    Source("1976-1979", "Data_1976_-_1979.csv", "https://files.ontario.ca/moe_mapping/downloads/2Water/PWQMN_historical/PWQMN_OpenData_1976-1979n.csv", "legacy_a", "utf-8"),
    Source("1980-1984", "Data_1980_-_1984.csv", "https://files.ontario.ca/moe_mapping/downloads/2Water/PWQMN_historical/PWQMN_OpenData_1980-1984n.csv", "legacy_a", "utf-8"),
    Source("1985-1989", "Data_1985_-_1989.csv", "https://files.ontario.ca/moe_mapping/downloads/2Water/PWQMN_historical/PWQMN_OpenData_1985-1989n.csv", "legacy_a", "utf-8"),
    Source("1990-1994", "Data_1990_-_1994.csv", "https://files.ontario.ca/moe_mapping/downloads/2Water/PWQMN_historical/PWQMN_OpenData_1990-1994n.csv", "legacy_a", "utf-8"),
    Source("1995-1999", "Data_1995_-_1999.csv", "https://files.ontario.ca/moe_mapping/downloads/2Water/PWQMN_historical/PWQMN_OpenData_1995-1999n.csv", "legacy_a", "utf-8"),
    Source("2000-2009", "Data_2000_-_2009.csv", "https://files.ontario.ca/moe_mapping/downloads/2Water/PWQMN/PWQMN-2000_2009.csv", "legacy_b", "utf-8"),
    Source("2010-2018", "Data_2010_-_2018.csv", "https://files.ontario.ca/moe_mapping/downloads/2Water/PWQMN/PWQMN-2010_2018.csv", "legacy_b", "utf-8"),
    Source("2019-March 2021", "Data_2019_-_March_2021.csv", "https://files.ontario.ca/moe_mapping/downloads/2Water/PWQMN/PWQMN_2019-2021Marn.csv", "legacy_c", "utf-8"),
    Source("March 2021-2024", "Data_March_2021_-_2024.csv", "https://files.ontario.ca/moe_mapping/downloads/2Water/PWQMN/PWQMN_March2021-2024.csv", "modern", "latin-1"),
    Source("2025", "Data_2025.csv", "https://files.ontario.ca/moe_mapping/downloads/2Water/PWQMN/PWQMN_2025.csv", "modern", "latin-1"),
)

STATIONS_URL = (
    "https://files.ontario.ca/moe_mapping/downloads/2Water/PWQMN/"
    "PWQMN-Stations.csv"
)
PARAMETER_LOOKUP_URL = (
    "https://files.ontario.ca/moe_mapping/downloads/2Water/PWQMN/"
    "ANALYTE_PARM_LOOKUP_EN_2025.csv"
)

CORE_ANALYTES = {
    "CLIDUR": {"name": "Chloride", "unit": "mg/L", "mad_floor": 0.5},
    "PPUT": {"name": "Total phosphorus", "unit": "mg/L", "mad_floor": 0.005},
    "NNOTUR": {"name": "Nitrate + nitrite", "unit": "mg/L", "mad_floor": 0.05},
    "RSP": {"name": "Suspended solids", "unit": "mg/L", "mad_floor": 0.5},
}

ATTRIBUTION = (
    "Contains information licensed under the Open Government Licence - Ontario. "
    "Source: Ontario Ministry of the Environment, Conservation and Parks, "
    "Provincial (Stream) Water Quality Monitoring Network (PWQMN)."
)
