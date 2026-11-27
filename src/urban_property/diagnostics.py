"""Run robustness specifications around the preferred hedonic model."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from urban_property.estimate_models import absorb_two_way, fit_ols_clustered


@dataclass(frozen=True)
class RobustnessSpec:
    spec_id: str
    label: str
    outcome: str
    exposure: str
    sample: str = "all"
    location_effect: str = "lsoa21_code"
    time_effect: str = "transaction_month"
    exposure_kind: str = "binary"


SPECS = [
    RobustnessSpec("r01_primary", "Primary specification", "log_sale_price", "within_800m_station"),
    RobustnessSpec("r02_real_price", "Real 2024 price", "log_real_sale_price", "within_800m_station"),
    RobustnessSpec("r03_within_400m", "Within 400 m", "log_sale_price", "within_400m_station"),
    RobustnessSpec("r04_within_1000m", "Within 1,000 m", "log_sale_price", "within_1000m_station"),
    RobustnessSpec(
        "r05_distance_km",
        "Continuous distance",
        "log_sale_price",
        "distance_km",
        exposure_kind="continuous_km",
    ),
    RobustnessSpec(
        "r06_log_distance",
        "Log distance",
        "log_sale_price",
        "log_distance_to_nearest_station",
        exposure_kind="elasticity",
    ),
    RobustnessSpec(
        "r07_distance_bands",
        "Distance bands",
        "log_sale_price",
        "distance_bands",
        exposure_kind="bands",
    ),
    RobustnessSpec("r08_flats", "Flats only", "log_sale_price", "within_800m_station", sample="flats"),
    RobustnessSpec("r09_houses", "Houses only", "log_sale_price", "within_800m_station", sample="houses"),
    RobustnessSpec(
        "r10_exclude_new_build",
        "Exclude new builds",
        "log_sale_price",
        "within_800m_station",
        sample="existing_only",
    ),
    RobustnessSpec(
        "r11_early_period",
        "2021–2023",
        "log_sale_price",
        "within_800m_station",
        sample="early",
    ),
    RobustnessSpec(
        "r12_late_period",
        "2024–2025",
        "log_sale_price",
        "within_800m_station",
        sample="late",
    ),
    RobustnessSpec(
        "r13_borough_effects",
        "Borough fixed effects",
        "log_sale_price",
        "within_800m_station",
        location_effect="local_authority_code",
    ),
    RobustnessSpec(
        "r14_quarter_effects",
        "Quarter effects",
        "log_sale_price",
        "within_800m_station",
        time_effect="transaction_quarter",
    ),
]

DISTANCE_ORDER = [
    "0-250m",
    "250-500m",
    "500-800m",
    "800-1200m",
    "1200-2000m",
    "2000m+",
]


def select_sample(frame: pd.DataFrame, sample: str) -> pd.DataFrame:
    """Apply a documented robustness-sample restriction."""
    if sample == "all":
        mask = frame["base_model_sample"]
    elif sample == "flats":
        mask = frame["base_model_sample"] & frame["property_type"].eq("flat_maisonette")
    elif sample == "houses":
        mask = frame["base_model_sample"] & ~frame["property_type"].eq("flat_maisonette")
    elif sample == "existing_only":
        mask = frame["base_model_sample"] & ~frame["new_build"]
    elif sample == "early":
        mask = frame["base_model_sample"] & frame["transaction_year"].le(2023)
    elif sample == "late":
        mask = frame["base_model_sample"] & frame["transaction_year"].ge(2024)
    else:
        raise ValueError(f"Unknown sample rule: {sample}")
    return frame.loc[mask].reset_index(drop=True)


def property_controls(frame: pd.DataFrame) -> pd.DataFrame:
    """Return property controls, dropping columns constant within a subsample."""
    controls = pd.DataFrame(index=frame.index)
    categories = [
        category
        for category in ["flat_maisonette", "terraced", "semi_detached", "detached"]
        if frame["property_type"].eq(category).any()
    ]
    if len(categories) > 1:
        property_type = pd.Categorical(frame["property_type"], categories=categories)
        dummies = pd.get_dummies(
            property_type, prefix="property_type", dtype=float, drop_first=True
        )
        controls = pd.concat([controls, dummies], axis=1)
    controls["new_build"] = frame["new_build"].astype(float)
    controls["tenure_freehold"] = frame["tenure"].eq("freehold").astype(float)
    return controls.loc[:, controls.nunique(dropna=False).gt(1)]


def exposure_design(frame: pd.DataFrame, spec: RobustnessSpec) -> tuple[pd.DataFrame, list[str]]:
    """Construct the exposure columns and identify reported primary terms."""
    if spec.exposure == "distance_km":
        exposure = pd.DataFrame(
            {"distance_to_nearest_station_km": frame["distance_to_nearest_station_m"] / 1_000}
        )
        return exposure, exposure.columns.tolist()
    if spec.exposure == "distance_bands":
        bands = pd.Categorical(
            frame["station_distance_band"], categories=DISTANCE_ORDER, ordered=True
        )
        dummies = pd.get_dummies(bands, prefix="distance_band", dtype=float)
        reference = "distance_band_2000m+"
        if reference in dummies:
            dummies = dummies.drop(columns=reference)
        return dummies, dummies.columns.tolist()
    exposure = pd.DataFrame({spec.exposure: frame[spec.exposure].astype(float)})
    return exposure, [spec.exposure]


def estimate_robustness_spec(
    frame: pd.DataFrame, spec: RobustnessSpec
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Estimate one absorbed fixed-effect robustness specification."""
    sample = select_sample(frame, spec.sample)
    exposure, primary_terms = exposure_design(sample, spec)
    controls = property_controls(sample)
    design = pd.concat([exposure, controls], axis=1)
    design = design.loc[:, design.nunique(dropna=False).gt(1)]
    primary_terms = [term for term in primary_terms if term in design]
    if not primary_terms:
        raise ValueError(f"{spec.spec_id} has no estimable primary exposure")

    location_codes, locations = pd.factorize(sample[spec.location_effect], sort=True)
    time_codes, times = pd.factorize(sample[spec.time_effect], sort=True)
    lsoa_codes, _ = pd.factorize(sample["lsoa21_code"], sort=True)
    combined = np.column_stack(
        [sample[spec.outcome].to_numpy(dtype=float), design.to_numpy(dtype=float)]
    )
    absorbed, iterations, final_change = absorb_two_way(
        combined, location_codes, time_codes
    )
    absorbed_dof = (len(locations) - 1) + (len(times) - 1)
    result = fit_ols_clustered(
        spec.spec_id,
        absorbed[:, 0],
        absorbed[:, 1:],
        design.columns.tolist(),
        lsoa_codes,
        absorbed_dof=absorbed_dof,
    )
    coefficients = result.coefficients.rename(columns={"model_id": "spec_id"}).copy()
    coefficients.insert(1, "specification_label", spec.label)
    coefficients["outcome"] = spec.outcome
    coefficients["sample_rule"] = spec.sample
    coefficients["location_effect"] = spec.location_effect
    coefficients["time_effect"] = spec.time_effect
    coefficients["exposure_kind"] = spec.exposure_kind
    coefficients["is_primary_term"] = coefficients["term"].isin(primary_terms)
    metadata = {
        "spec_id": spec.spec_id,
        "label": spec.label,
        "observations": result.nobs,
        "lsoa_clusters": result.clusters,
        "location_fixed_effect_groups": len(locations),
        "time_fixed_effect_groups": len(times),
        "estimated_regressors": result.regressors,
        "absorbed_fixed_effect_dof": absorbed_dof,
        "within_r_squared": result.r_squared,
        "adjusted_within_r_squared": result.adjusted_r_squared,
        "residual_standard_error": result.residual_std_error,
        "condition_number": result.condition_number,
        "absorption_iterations": iterations,
        "absorption_final_change": final_change,
    }
    return coefficients, metadata


def create_robustness_plot(main_effects: pd.DataFrame, path: Path) -> None:
    """Plot comparable binary within-distance estimates and confidence intervals."""
    comparable = main_effects.loc[
        main_effects["exposure_kind"].eq("binary")
        & ~main_effects["spec_id"].eq("r13_borough_effects")
    ].copy()
    comparable = comparable.sort_values("spec_id", ascending=False)
    positions = np.arange(len(comparable))
    lower = comparable["percentage_effect"] - comparable["percentage_effect_ci_low"]
    upper = comparable["percentage_effect_ci_high"] - comparable["percentage_effect"]
    figure, axis = plt.subplots(figsize=(9, 6.5))
    axis.errorbar(
        comparable["percentage_effect"],
        positions,
        xerr=np.vstack([lower, upper]),
        fmt="o",
        color="#28658B",
        ecolor="#28658B",
        capsize=4,
        linewidth=1.8,
    )
    axis.axvline(0, color="#444444", linestyle="--", linewidth=1)
    axis.set_yticks(positions, comparable["specification_label"])
    axis.set(
        title="Robustness of station-proximity price associations",
        xlabel="Estimated price difference (%)",
        ylabel="",
    )
    axis.spines[["top", "right"]].set_visible(False)
    axis.grid(axis="x", alpha=0.25)
    path.parent.mkdir(parents=True, exist_ok=True)
    figure.tight_layout()
    figure.savefig(path, dpi=180, bbox_inches="tight")
    plt.close(figure)


def run_robustness_analysis(
    dataset_path: Path,
    coefficients_path: Path,
    summary_path: Path,
    main_effects_path: Path,
    plot_path: Path,
    audit_path: Path,
) -> dict[str, Any]:
    """Estimate all Phase 9 robustness specifications and write outputs."""
    columns = [
        "log_sale_price",
        "log_real_sale_price",
        "within_400m_station",
        "within_800m_station",
        "within_1000m_station",
        "distance_to_nearest_station_m",
        "log_distance_to_nearest_station",
        "station_distance_band",
        "property_type",
        "new_build",
        "tenure",
        "transaction_year",
        "transaction_month",
        "transaction_quarter",
        "lsoa21_code",
        "local_authority_code",
        "base_model_sample",
    ]
    frame = pd.read_parquet(dataset_path, columns=columns)
    coefficient_parts: list[pd.DataFrame] = []
    metadata: list[dict[str, Any]] = []
    for spec in SPECS:
        print(f"Estimating {spec.spec_id}: {spec.label}", flush=True)
        coefficients, spec_metadata = estimate_robustness_spec(frame, spec)
        coefficient_parts.append(coefficients)
        metadata.append(spec_metadata)
    coefficients = pd.concat(coefficient_parts, ignore_index=True)
    summary = pd.DataFrame(metadata)
    main_effects = coefficients.loc[coefficients["is_primary_term"]].reset_index(drop=True)
    for path in [coefficients_path, summary_path, main_effects_path, plot_path, audit_path]:
        path.parent.mkdir(parents=True, exist_ok=True)
    coefficients.to_csv(coefficients_path, index=False)
    summary.to_csv(summary_path, index=False)
    main_effects.to_csv(main_effects_path, index=False)
    create_robustness_plot(main_effects, plot_path)

    binary_effects = main_effects.loc[main_effects["exposure_kind"].eq("binary")]
    audit = {
        "schema_version": "1.0.0",
        "generated_utc": datetime.now(UTC).replace(microsecond=0).isoformat(),
        "input": dataset_path.as_posix(),
        "specifications_estimated": len(SPECS),
        "standard_errors": "clustered by 2021 LSOA",
        "binary_effect_range": {
            "minimum_percentage_effect": float(binary_effects["percentage_effect"].min()),
            "maximum_percentage_effect": float(binary_effects["percentage_effect"].max()),
        },
        "outputs": {
            "coefficients": coefficients_path.as_posix(),
            "summary": summary_path.as_posix(),
            "main_effects": main_effects_path.as_posix(),
            "plot": plot_path.as_posix(),
        },
        "interpretation_rule": (
            "Robustness estimates remain conditional associations. Specification stability "
            "does not create causal identification."
        ),
    }
    audit_path.write_text(json.dumps(audit, indent=2) + "\n", encoding="utf-8")
    return audit
