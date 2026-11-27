"""Run Phase 9 model robustness and alternative specifications."""

from __future__ import annotations

import argparse
from pathlib import Path

from urban_property.diagnostics import run_robustness_analysis


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--dataset",
        type=Path,
        default=Path("data/processed/london_model_base.parquet"),
    )
    parser.add_argument(
        "--coefficients",
        type=Path,
        default=Path("outputs/tables/robustness/robustness_coefficients.csv"),
    )
    parser.add_argument(
        "--summary",
        type=Path,
        default=Path("outputs/tables/robustness/robustness_summary.csv"),
    )
    parser.add_argument(
        "--main-effects",
        type=Path,
        default=Path("outputs/tables/robustness/robustness_main_effects.csv"),
    )
    parser.add_argument(
        "--plot",
        type=Path,
        default=Path("outputs/figures/models/robustness_binary_effects.png"),
    )
    parser.add_argument(
        "--audit",
        type=Path,
        default=Path("outputs/models/robustness_audit.json"),
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    audit = run_robustness_analysis(
        args.dataset,
        args.coefficients,
        args.summary,
        args.main_effects,
        args.plot,
        args.audit,
    )
    effect_range = audit["binary_effect_range"]
    print(f"Estimated {audit['specifications_estimated']} robustness specifications")
    print(
        "Binary-effect range: "
        f"{effect_range['minimum_percentage_effect']:.2f}% to "
        f"{effect_range['maximum_percentage_effect']:.2f}%"
    )
    print(f"Audit: {args.audit}")


if __name__ == "__main__":
    main()
