from __future__ import annotations

import argparse
import json
from pathlib import Path

from watershed_watch.ingestion import download_snapshot
from watershed_watch.pipeline import build_lakehouse, publish_gold


ROOT = Path(__file__).resolve().parent


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Build Ontario Watershed Watch Bronze, Silver, and Gold assets."
    )
    parser.add_argument(
        "--source-dir",
        type=Path,
        default=ROOT / "data" / "bronze",
        help="Directory containing the 12 official CSVs and two lookup files.",
    )
    parser.add_argument(
        "--database",
        type=Path,
        default=ROOT / "data" / "silver" / "watershed_watch.duckdb",
    )
    parser.add_argument("--gold-dir", type=Path, default=ROOT / "data" / "gold")
    parser.add_argument(
        "--download",
        action="store_true",
        help="Download/refresh missing official files before processing.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    source_dir = args.source_dir
    if args.download:
        manifest = download_snapshot(args.source_dir)
        source_dir = Path(str(manifest["snapshot_path"]))
    manifest_path = source_dir / "snapshot_manifest.json"
    connection = build_lakehouse(source_dir, args.database)
    highlights = publish_gold(connection, args.gold_dir, manifest_path)
    print(json.dumps(highlights["snapshot"], indent=2))


if __name__ == "__main__":
    main()
