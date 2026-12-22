"""Export audited Gold tables and Natural Earth lake outlines for the browser atlas."""

import argparse
import csv
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parent
GOLD = ROOT / "data" / "gold"
ATLAS = ROOT / "docs" / "atlas"
CODES = ("CLIDUR", "PPUT", "NNOTUR", "RSP")


def csv_rows(name):
    with (GOLD / name).open(encoding="utf-8", newline="") as source:
        return list(csv.DictReader(source))


def write_json(name, value):
    (ATLAS / name).write_text(
        json.dumps(value, ensure_ascii=False, separators=(",", ":"), allow_nan=False) + "\n",
        encoding="utf-8",
    )


def lake_outlines(source):
    outlines = []
    for feature in json.loads(source.read_text(encoding="utf-8"))["features"]:
        geometry = feature["geometry"]
        polygons = [geometry["coordinates"]] if geometry["type"] == "Polygon" else geometry["coordinates"]
        for polygon in polygons:
            outer = polygon[0]
            longitudes, latitudes = zip(*outer)
            if max(longitudes) < -98 or min(longitudes) > -70 or max(latitudes) < 38 or min(latitudes) > 54:
                continue
            if max(longitudes) - min(longitudes) < 0.2 and max(latitudes) - min(latitudes) < 0.2:
                continue
            rings = []
            for ring in polygon:
                sampled = [ring[0]]
                for lon, lat in ring[1:-1]:
                    previous_lon, previous_lat = sampled[-1]
                    if math.hypot(lon - previous_lon, lat - previous_lat) >= 0.026:
                        sampled.append([lon, lat])
                if len(sampled) >= 3:
                    rings.append([[round(lon, 3), round(lat, 3)] for lon, lat in sampled])
            if rings:
                outlines.append(rings)
    if len(outlines) < 5:
        raise ValueError("The lake layer is incomplete")
    return outlines


def build(lakes_path):
    audit = json.loads((GOLD / "verified_highlights.json").read_text(encoding="utf-8"))
    network = [
        [int(row["year"]), int(row["measurements"]), int(row["sampled_stations"])]
        for row in csv_rows("annual_network.csv")
    ]
    if sum(row[1] for row in network) != audit["snapshot"]["silver_rows"]:
        raise ValueError("Annual measurements do not reconcile to the Silver table")
    site_rows = csv_rows("latest_station_summary.csv")
    if len(site_rows) != len({(r["analyte_code"], r["station_id"]) for r in site_rows}):
        raise ValueError("Repeated analyte and station key")
    if {r["analyte_code"] for r in site_rows} != set(CODES):
        raise ValueError("Unexpected analyte set")
    ATLAS.mkdir(parents=True, exist_ok=True)
    for code in CODES:
        stations = []
        for row in site_rows:
            if row["analyte_code"] != code:
                continue
            station_id = row["station_id"]
            if not station_id.strip():
                raise ValueError(f"Invalid station identifier {station_id}")
            coordinates = None
            if row["latitude"] and row["longitude"]:
                coordinates = [round(float(row["longitude"]), 6), round(float(row["latitude"]), 6)]
                if not (-96 <= coordinates[0] <= -73 and 41 <= coordinates[1] <= 58):
                    raise ValueError(f"Unexpected location for {station_id}")
            total, censored = int(row["measurements"]), int(row["bdl_rows"])
            if total <= 0 or not 0 <= censored <= total:
                raise ValueError(f"Invalid sample count for {station_id}")
            stations.append([
                station_id, row["waterbody_name"], row["location_description"], coordinates,
                round(float(row["station_median"]), 9), round(float(row["station_p90"]), 9),
                total, censored, row["latest_sample_date"],
            ])
        write_json(code + ".json", stations)

    trends = [
        [row["analyte_code"], int(row["year"]), float(row["median_of_station_medians"]), int(row["common_stations"])]
        for row in csv_rows("balanced_site_trends.csv")
    ]
    write_json("audit.json", {"snapshot": audit["snapshot"], "network": network, "matched": trends})
    write_json("lakes.json", lake_outlines(lakes_path))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lakes", type=Path, help="Natural Earth 1:10m lakes GeoJSON")
    build(parser.parse_args().lakes)
