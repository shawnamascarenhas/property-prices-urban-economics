"""Command-line entry point for HMLR transaction cleaning."""

from __future__ import annotations

import argparse
from pathlib import Path

from urban_property.clean_transactions import clean_transactions


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "inputs",
        nargs="*",
        type=Path,
        default=None,
        help="Headerless HMLR CSV files; defaults to data/raw/hmlr/pp-*.csv",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("data/interim/hmlr_transactions_clean.parquet"),
    )
    parser.add_argument(
        "--audit",
        type=Path,
        default=Path("data/interim/hmlr_cleaning_audit.json"),
    )
    parser.add_argument("--chunk-size", type=int, default=200_000)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    inputs = args.inputs or sorted(Path("data/raw/hmlr").glob("pp-*.csv"))
    if not inputs:
        raise SystemExit("No HMLR annual CSV inputs found")
    audit = clean_transactions(inputs, args.output, args.audit, args.chunk_size)
    totals = audit["totals"]
    print(
        f"Cleaned {totals['raw_rows']:,} raw rows to "
        f"{totals['output_rows']:,} output rows; "
        f"price bounds £{audit['rules']['lower_price_bound_gbp']:,} to "
        f"£{audit['rules']['upper_price_bound_gbp']:,}"
    )
    print(f"Output: {args.output}")
    print(f"Audit: {args.audit}")


if __name__ == "__main__":
    main()
