"""Build rail-station proximity features for Greater London transactions."""

from __future__ import annotations

import argparse
from pathlib import Path

from urban_property.build_transport_features import build_transport_features


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--transactions",
        type=Path,
        default=Path("data/interim/london_transactions_geocoded.parquet"),
    )
    parser.add_argument(
        "--naptan",
        type=Path,
        default=Path("data/raw/transport/naptan/naptan-london-490.csv"),
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("data/processed/london_transactions_transport.parquet"),
    )
    parser.add_argument(
        "--stations-output",
        type=Path,
        default=Path("data/processed/london_rail_station_complexes.parquet"),
    )
    parser.add_argument(
        "--audit",
        type=Path,
        default=Path("data/processed/transport_feature_audit.json"),
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    audit = build_transport_features(
        args.transactions,
        args.naptan,
        args.output,
        args.stations_output,
        args.audit,
    )
    print(
        f"Created transport features for {audit['output_rows']:,} transactions "
        f"using {audit['station_layer']['station_complexes']:,} station complexes"
    )
    print(f"Median nearest-station distance: {audit['distance_metres']['median']:,.0f} m")
    print(f"Output: {args.output}")
    print(f"Stations: {args.stations_output}")
    print(f"Audit: {args.audit}")


if __name__ == "__main__":
    main()
