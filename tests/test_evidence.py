import json
from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
GOLD = ROOT / "data" / "gold"


def test_verified_snapshot_is_large_and_date_bounded() -> None:
    quality = json.loads((GOLD / "quality_report.json").read_text(encoding="utf-8"))
    assert quality["raw_rows"] == 7_810_461
    assert quality["start_date"] == "1964-06-10"
    assert quality["end_date"] == "2025-12-09"
    assert quality["invalid_dates"] == 0


def test_gold_outputs_have_expected_analytes() -> None:
    summary = pd.read_csv(GOLD / "core_analyte_summary.csv")
    assert {"CLIDUR", "PPUT", "NNOTUR", "RSP"}.issubset(
        set(summary["analyte_code"])
    )


def test_anomaly_signals_are_explicitly_non_regulatory() -> None:
    highlights = json.loads(
        (GOLD / "verified_highlights.json").read_text(encoding="utf-8")
    )
    assert "not regulatory" in highlights["interpretation"]


def test_source_manifest_is_complete_and_portable() -> None:
    manifest = json.loads(
        (GOLD / "source_snapshot_manifest.json").read_text(encoding="utf-8")
    )
    assert manifest["snapshot_id"] == "20260807T163738031569"
    assert len(manifest["files"]) == 14
    assert all(record["resource_id"] for record in manifest["files"])
    assert all(len(record["sha256"]) == 64 for record in manifest["files"])
    assert "snapshot_path" not in manifest
