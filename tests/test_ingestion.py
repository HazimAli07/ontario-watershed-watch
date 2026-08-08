from watershed_watch.ingestion import (
    canonical_unit,
    convert_core_value,
    normalize_station_id,
    parse_numeric_result,
)


def test_station_id_preserves_leading_zeroes() -> None:
    assert normalize_station_id(" '08002202402 ") == "08002202402"


def test_numeric_result_parses_censored_value() -> None:
    value, below_detection = parse_numeric_result("<0.5")
    assert value == 0.5
    assert below_detection is True


def test_numeric_result_handles_scientific_notation() -> None:
    assert parse_numeric_result("1.89E+02") == (189.0, False)


def test_unit_normalization_handles_modern_latin1_micro_sign() -> None:
    assert canonical_unit("µg/L") == "ug/L"
    assert canonical_unit("MILLIGRAM PER LITER") == "mg/L"


def test_total_phosphorus_micrograms_convert_to_milligrams() -> None:
    assert convert_core_value("PPUT", 365.0, "ug/L") == (0.365, "mg/L")
