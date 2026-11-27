"""Build the base econometric dataset and constant-price outcomes."""

from __future__ import annotations

import argparse
from pathlib import Path

from urban_property.build_model_dataset import build_model_dataset


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--transactions",
        type=Path,
        default=Path("data/processed/london_transactions_transport.parquet"),
    )
    parser.add_argument(
        "--cpi",
        type=Path,
        default=Path("data/raw/inflation/ons-cpi-d7bt.csv"),
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("data/processed/london_model_base.parquet"),
    )
    parser.add_argument(
        "--audit",
        type=Path,
        default=Path("data/processed/model_dataset_audit.json"),
    )
    parser.add_argument("--reference-year", type=int, default=2024)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    audit = build_model_dataset(
        args.transactions,
        args.cpi,
        args.output,
        args.audit,
        args.reference_year,
    )
    totals = audit["totals"]
    print(
        f"Created base model dataset with {totals['base_model_sample_rows']:,} "
        f"eligible rows from {totals['input_rows']:,} transactions"
    )
    print(
        f"Real prices use the {audit['cpi']['reference_year']} annual-average "
        f"CPI index ({audit['cpi']['reference_index']})"
    )
    print(f"Output: {args.output}")
    print(f"Audit: {args.audit}")


if __name__ == "__main__":
    main()
