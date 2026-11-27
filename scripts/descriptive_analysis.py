"""Generate Phase 7 descriptive tables and figures."""

from __future__ import annotations

import argparse
from pathlib import Path

from urban_property.descriptive_analysis import run_descriptive_analysis


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--dataset",
        type=Path,
        default=Path("data/processed/london_model_base.parquet"),
    )
    parser.add_argument("--tables", type=Path, default=Path("outputs/tables/descriptive"))
    parser.add_argument("--figures", type=Path, default=Path("outputs/figures/descriptive"))
    parser.add_argument(
        "--audit",
        type=Path,
        default=Path("outputs/tables/descriptive_analysis_audit.json"),
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    audit = run_descriptive_analysis(args.dataset, args.tables, args.figures, args.audit)
    headline = audit["headline_descriptives"]
    print(f"Generated {len(audit['tables'])} tables and {len(audit['figures'])} figures")
    print(f"Median nominal price: £{headline['median_nominal_price_gbp']:,.0f}")
    print(f"Median station distance: {headline['median_station_distance_m']:,.0f} m")
    print(f"Audit: {args.audit}")


if __name__ == "__main__":
    main()
