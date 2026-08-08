from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path

import requests

from .config import (
    CKAN_PACKAGE_URL,
    MEASUREMENT_SOURCES,
    PARAMETER_LOOKUP_URL,
    STATIONS_URL,
)


def normalize_station_id(value: object) -> str:
    """Preserve leading zeroes while removing the catalogue's display apostrophe."""
    if value is None:
        return ""
    return str(value).strip().lstrip("'")


def parse_numeric_result(value: object) -> tuple[float | None, bool]:
    """Return the numeric component and whether the source expressed a '<' result."""
    if value is None:
        return None, False
    text = str(value).strip().replace(",", "")
    if not text:
        return None, False
    below_detection = text.startswith("<")
    match = re.search(r"[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?", text)
    if match is None:
        return None, below_detection
    return float(match.group(0)), below_detection


def canonical_unit(value: object, analyte_name: str = "") -> str:
    if value is None:
        return "unitless"
    text = str(value).strip()
    folded = text.casefold().replace("µ", "u").replace("μ", "u")
    if folded in {"milligram per liter", "mg/l", "mgl"}:
        return "mg/L"
    if folded in {"microgram per liter", "ug/l"}:
        return "ug/L"
    if folded in {"micro siemens per centimeter", "us/cm", "µs/cm", "umho/cm", "usiem/cm"}:
        return "uS/cm"
    if analyte_name.casefold() in {"conductivity", "specific conductance"} and folded == "s/cm":
        return "uS/cm"
    if not text or folded == "no dimension/scale":
        return "unitless"
    return text


def convert_core_value(analyte_code: str, value: float | None, unit: str) -> tuple[float | None, str]:
    if value is None:
        return None, unit
    if analyte_code.upper() == "PPUT" and unit == "ug/L":
        return value / 1000.0, "mg/L"
    return value, unit


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _download(url: str, path: Path) -> dict[str, object]:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        temporary = path.with_suffix(path.suffix + ".part")
        with requests.get(url, stream=True, timeout=120) as response:
            response.raise_for_status()
            with temporary.open("wb") as handle:
                for chunk in response.iter_content(chunk_size=1024 * 1024):
                    if chunk:
                        handle.write(chunk)
        temporary.replace(path)
    return {
        "url": url,
        "local_name": path.name,
        "bytes": path.stat().st_size,
        "sha256": sha256_file(path),
    }


def download_snapshot(target_dir: Path) -> dict[str, object]:
    """Resolve the live package and land one immutable, metadata-keyed snapshot."""
    target_dir.mkdir(parents=True, exist_ok=True)
    package_response = requests.get(CKAN_PACKAGE_URL, timeout=60)
    package_response.raise_for_status()
    package = package_response.json()["result"]

    snapshot_id = re.sub(r"[^0-9A-Za-z]+", "", package["metadata_modified"])
    snapshot_dir = target_dir / "snapshots" / snapshot_id
    snapshot_dir.mkdir(parents=True, exist_ok=True)
    live_by_url = {resource["url"]: resource for resource in package["resources"]}

    def land(url: str, local_name: str) -> dict[str, object]:
        if url not in live_by_url:
            raise RuntimeError(f"The live CKAN manifest no longer contains {url}")
        live = live_by_url[url]
        record = _download(live["url"], snapshot_dir / local_name)
        record.update(
            resource_id=live.get("id"),
            resource_name=live.get("name"),
            ckan_hash=live.get("hash"),
            ckan_metadata_modified=live.get("metadata_modified"),
            datastore_contains_all_records=live.get(
                "datastore_contains_all_records_of_source_file"
            ),
        )
        return record

    files: list[dict[str, object]] = []
    for source in MEASUREMENT_SOURCES:
        record = land(source.url, source.local_name)
        record.update(period=source.period, schema_family=source.schema_family)
        files.append(record)
    files.append(land(STATIONS_URL, "stations.csv"))
    files.append(land(PARAMETER_LOOKUP_URL, "parameter_lookup.csv"))

    manifest = {
        "dataset_title": package["title"],
        "package_metadata_modified": package["metadata_modified"],
        "snapshot_id": snapshot_id,
        "retrieved_at_utc": datetime.now(timezone.utc).isoformat(),
        "files": files,
    }
    (snapshot_dir / "snapshot_manifest.json").write_text(
        json.dumps(manifest, indent=2), encoding="utf-8"
    )
    return {**manifest, "snapshot_path": str(snapshot_dir.resolve())}


def validate_source_dir(source_dir: Path) -> None:
    required = [source.local_name for source in MEASUREMENT_SOURCES]
    required.extend(["stations.csv", "parameter_lookup.csv"])
    missing = [name for name in required if not (source_dir / name).exists()]
    if missing:
        raise FileNotFoundError(
            "Missing required PWQMN files: " + ", ".join(sorted(missing))
        )
