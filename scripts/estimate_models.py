"""Estimate the Phase 8 sequential hedonic regression models."""

from __future__ import annotations

import argparse
from pathlib import Path

from urban_property.estimate_models import run_estimation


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
        default=Path("outputs/tables/models/regression_coefficients.csv"),
    )
    parser.add_argument(
        "--summary",
        type=Path,
        default=Path("outputs/tables/models/model_summary.csv"),
    )
    parser.add_argument(
        "--main-effects",
        type=Path,
        default=Path("outputs/tables/models/within_800m_effects.csv"),
    )
    parser.add_argument(
        "--audit",
        type=Path,
        default=Path("outputs/models/model_estimation_audit.json"),
    )
    parser.add_argument(
        "--effect-plot",
        type=Path,
        default=Path("outputs/figures/models/within_800m_model_sequence.png"),
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    audit = run_estimation(
        args.dataset,
        args.coefficients,
        args.summary,
        args.main_effects,
        args.effect_plot,
        args.audit,
    )
    preferred = audit["preferred_estimate"]
    print(f"Estimated {len(audit['models'])} sequential models")
    print(
        "Preferred within-800m association: "
        f"{preferred['percentage_effect']:.2f}% "
        f"(95% CI {preferred['percentage_effect_ci_low']:.2f}% to "
        f"{preferred['percentage_effect_ci_high']:.2f}%)"
    )
    print(f"Audit: {args.audit}")


if __name__ == "__main__":
    main()
