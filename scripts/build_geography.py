"""Build the official-postcode Greater London transaction sample."""

from __future__ import annotations

import argparse
from pathlib import Path

from urban_property.build_geography import build_geography


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--transactions",
        type=Path,
        default=Path("data/interim/hmlr_transactions_clean.parquet"),
    )
    parser.add_argument(
        "--postcode-archive",
        type=Path,
        default=Path("data/raw/ons_postcodes/ONSPD_AUG_2026.zip"),
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("data/interim/london_transactions_geocoded.parquet"),
    )
    parser.add_argument(
        "--audit",
        type=Path,
        default=Path("data/interim/geography_join_audit.json"),
    )
    parser.add_argument(
        "--map",
        type=Path,
        default=Path("outputs/maps/london_transaction_location_validation.png"),
    )
    parser.add_argument(
        "--unmatched",
        type=Path,
        default=Path("data/interim/unmatched_transaction_postcodes.csv"),
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    audit = build_geography(
        args.transactions,
        args.postcode_archive,
        args.output,
        args.audit,
        args.map,
        args.unmatched,
    )
    totals = audit["totals"]
    print(
        f"Matched {totals['matched_postcode']:,} of "
        f"{totals['input_transactions']:,} transactions; retained "
        f"{audit['output_rows']:,} valid Greater London rows"
    )
    print(f"Output: {args.output}")
    print(f"Audit: {args.audit}")
    print(f"Map: {args.map}")
    print(f"Unmatched postcode audit: {args.unmatched}")


if __name__ == "__main__":
    main()
