"""Estimate sequential hedonic regressions with clustered standard errors."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats


@dataclass
class ModelResult:
    model_id: str
    coefficients: pd.DataFrame
    nobs: int
    clusters: int
    regressors: int
    absorbed_dof: int
    r_squared: float
    adjusted_r_squared: float
    residual_std_error: float
    condition_number: float


def core_design(frame: pd.DataFrame) -> pd.DataFrame:
    """Create the interpretable core property and accessibility regressors."""
    design = pd.DataFrame(index=frame.index)
    design["within_800m_station"] = frame["within_800m_station"].astype(float)
    property_dummies = pd.get_dummies(
        frame["property_type"], prefix="property_type", dtype=float
    )
    for name in [
        "property_type_terraced",
        "property_type_semi_detached",
        "property_type_detached",
    ]:
        design[name] = property_dummies.get(name, 0.0)
    design["new_build"] = frame["new_build"].astype(float)
    design["tenure_freehold"] = frame["tenure"].eq("freehold").astype(float)
    return design


def demean_by_codes(values: np.ndarray, codes: np.ndarray, groups: int) -> np.ndarray:
    """Subtract group means from every column of a dense matrix."""
    result = values.copy()
    counts = np.bincount(codes, minlength=groups).astype(float)
    for column in range(result.shape[1]):
        sums = np.bincount(codes, weights=result[:, column], minlength=groups)
        result[:, column] -= (sums / counts)[codes]
    return result


def absorb_two_way(
    values: np.ndarray,
    group_one: np.ndarray,
    group_two: np.ndarray,
    tolerance: float = 1e-10,
    max_iterations: int = 200,
) -> tuple[np.ndarray, int, float]:
    """Absorb two sets of fixed effects by alternating projections."""
    transformed = values.astype(float, copy=True)
    groups_one = int(group_one.max()) + 1
    groups_two = int(group_two.max()) + 1
    final_change = np.inf
    for iteration in range(1, max_iterations + 1):
        previous = transformed.copy()
        transformed = demean_by_codes(transformed, group_one, groups_one)
        transformed = demean_by_codes(transformed, group_two, groups_two)
        final_change = float(np.max(np.abs(transformed - previous)))
        if final_change < tolerance:
            return transformed, iteration, final_change
    raise RuntimeError(
        f"Two-way fixed-effect absorption failed to converge after {max_iterations} "
        f"iterations; maximum change={final_change}"
    )


def fit_ols_clustered(
    model_id: str,
    y: np.ndarray,
    x: np.ndarray,
    names: list[str],
    cluster_codes: np.ndarray,
    absorbed_dof: int = 0,
) -> ModelResult:
    """Fit OLS and calculate one-way cluster-robust covariance by LSOA."""
    beta, _, rank, singular_values = np.linalg.lstsq(x, y, rcond=None)
    if rank != x.shape[1]:
        raise ValueError(f"{model_id} design is rank deficient: {rank}/{x.shape[1]}")
    residuals = y - x @ beta
    nobs, regressors = x.shape
    clusters = int(cluster_codes.max()) + 1
    scores = np.zeros((clusters, regressors), dtype=float)
    np.add.at(scores, cluster_codes, x * residuals[:, None])
    bread = np.linalg.inv(x.T @ x)
    meat = scores.T @ scores
    effective_parameters = regressors + absorbed_dof
    correction = (clusters / (clusters - 1)) * (
        (nobs - 1) / (nobs - effective_parameters)
    )
    covariance = correction * bread @ meat @ bread
    standard_errors = np.sqrt(np.maximum(np.diag(covariance), 0))
    t_statistics = beta / standard_errors
    p_values = 2 * stats.t.sf(np.abs(t_statistics), df=clusters - 1)
    critical = stats.t.ppf(0.975, df=clusters - 1)

    centred_tss = float(((y - y.mean()) ** 2).sum())
    rss = float((residuals**2).sum())
    r_squared = 1 - rss / centred_tss
    residual_dof = nobs - effective_parameters
    adjusted_r_squared = 1 - (1 - r_squared) * (nobs - 1) / residual_dof
    coefficient_table = pd.DataFrame(
        {
            "model_id": model_id,
            "term": names,
            "coefficient": beta,
            "clustered_standard_error": standard_errors,
            "t_statistic": t_statistics,
            "p_value": p_values,
            "confidence_interval_low": beta - critical * standard_errors,
            "confidence_interval_high": beta + critical * standard_errors,
        }
    )
    coefficient_table["percentage_effect"] = 100 * (
        np.exp(coefficient_table["coefficient"]) - 1
    )
    coefficient_table["percentage_effect_ci_low"] = 100 * (
        np.exp(coefficient_table["confidence_interval_low"]) - 1
    )
    coefficient_table["percentage_effect_ci_high"] = 100 * (
        np.exp(coefficient_table["confidence_interval_high"]) - 1
    )
    intercept = coefficient_table["term"].eq("intercept")
    coefficient_table.loc[
        intercept,
        ["percentage_effect", "percentage_effect_ci_low", "percentage_effect_ci_high"],
    ] = np.nan
    return ModelResult(
        model_id=model_id,
        coefficients=coefficient_table,
        nobs=nobs,
        clusters=clusters,
        regressors=regressors,
        absorbed_dof=absorbed_dof,
        r_squared=r_squared,
        adjusted_r_squared=adjusted_r_squared,
        residual_std_error=float(np.sqrt(rss / residual_dof)),
        condition_number=float(singular_values.max() / singular_values.min()),
    )


def estimate_models(frame: pd.DataFrame) -> tuple[list[ModelResult], dict[str, Any]]:
    """Estimate the four preregistered sequential specifications."""
    sample = frame.loc[frame["base_model_sample"]].reset_index(drop=True)
    y = sample["log_sale_price"].to_numpy(dtype=float)
    lsoa_codes, lsoa_values = pd.factorize(sample["lsoa21_code"], sort=True)
    month_codes, month_values = pd.factorize(sample["transaction_month"], sort=True)
    core = core_design(sample)
    intercept = np.ones((len(sample), 1))

    results: list[ModelResult] = []
    m1_x = np.column_stack([intercept, core[["within_800m_station"]].to_numpy()])
    results.append(
        fit_ols_clustered(
            "m1_unadjusted",
            y,
            m1_x,
            ["intercept", "within_800m_station"],
            lsoa_codes,
        )
    )

    core_names = core.columns.tolist()
    m2_x = np.column_stack([intercept, core.to_numpy(dtype=float)])
    results.append(
        fit_ols_clustered(
            "m2_property_controls",
            y,
            m2_x,
            ["intercept", *core_names],
            lsoa_codes,
        )
    )

    month_dummies = pd.get_dummies(
        sample["transaction_month"], prefix="month", drop_first=True, dtype=float
    )
    m3_x = np.column_stack(
        [intercept, core.to_numpy(dtype=float), month_dummies.to_numpy(dtype=float)]
    )
    results.append(
        fit_ols_clustered(
            "m3_time_controls",
            y,
            m3_x,
            ["intercept", *core_names, *month_dummies.columns.tolist()],
            lsoa_codes,
        )
    )

    combined = np.column_stack([y, core.to_numpy(dtype=float)])
    absorbed, iterations, final_change = absorb_two_way(
        combined, lsoa_codes, month_codes
    )
    absorbed_y = absorbed[:, 0]
    absorbed_x = absorbed[:, 1:]
    absorbed_dof = (len(lsoa_values) - 1) + (len(month_values) - 1)
    results.append(
        fit_ols_clustered(
            "m4_preferred",
            absorbed_y,
            absorbed_x,
            core_names,
            lsoa_codes,
            absorbed_dof=absorbed_dof,
        )
    )
    diagnostics = {
        "sample_rows": len(sample),
        "lsoa_clusters": len(lsoa_values),
        "transaction_months": len(month_values),
        "fixed_effect_absorption": {
            "method": "alternating within-group projections",
            "iterations": iterations,
            "final_maximum_change": final_change,
            "tolerance": 1e-10,
        },
        "reference_categories": {
            "property_type": "flat_maisonette",
            "tenure": "leasehold",
            "new_build": "existing property (False)",
            "station_access": "more than 800 metres",
            "month_for_explicit_dummy_model": str(month_values[0]),
        },
    }
    return results, diagnostics


def write_model_outputs(
    results: list[ModelResult],
    diagnostics: dict[str, Any],
    coefficients_path: Path,
    summary_path: Path,
    main_effects_path: Path,
    effect_plot_path: Path,
    audit_path: Path,
) -> dict[str, Any]:
    """Write tidy coefficient, model-summary, and main-effect outputs."""
    coefficients = pd.concat([result.coefficients for result in results], ignore_index=True)
    summary = pd.DataFrame(
        [
            {
                "model_id": result.model_id,
                "observations": result.nobs,
                "lsoa_clusters": result.clusters,
                "estimated_regressors": result.regressors,
                "absorbed_fixed_effect_dof": result.absorbed_dof,
                "r_squared_type": (
                    "within after LSOA and month absorption"
                    if result.model_id == "m4_preferred"
                    else "levels"
                ),
                "r_squared": result.r_squared,
                "adjusted_r_squared": result.adjusted_r_squared,
                "residual_standard_error": result.residual_std_error,
                "condition_number": result.condition_number,
            }
            for result in results
        ]
    )
    main_effects = coefficients.loc[
        coefficients["term"].eq("within_800m_station")
    ].reset_index(drop=True)
    for path in [coefficients_path, summary_path, main_effects_path, audit_path]:
        path.parent.mkdir(parents=True, exist_ok=True)
    coefficients.to_csv(coefficients_path, index=False)
    summary.to_csv(summary_path, index=False)
    main_effects.to_csv(main_effects_path, index=False)
    labels = {
        "m1_unadjusted": "Unadjusted",
        "m2_property_controls": "Property controls",
        "m3_time_controls": "+ Month effects",
        "m4_preferred": "+ LSOA fixed effects",
    }
    plot_data = main_effects.copy()
    plot_data["label"] = plot_data["model_id"].map(labels)
    positions = np.arange(len(plot_data))
    lower_error = plot_data["percentage_effect"] - plot_data["percentage_effect_ci_low"]
    upper_error = plot_data["percentage_effect_ci_high"] - plot_data["percentage_effect"]
    figure, axis = plt.subplots(figsize=(8.5, 5.2))
    axis.errorbar(
        positions,
        plot_data["percentage_effect"],
        yerr=np.vstack([lower_error, upper_error]),
        fmt="o",
        color="#28658B",
        ecolor="#28658B",
        capsize=5,
        linewidth=2,
    )
    axis.axhline(0, color="#444444", linestyle="--", linewidth=1)
    axis.set_xticks(positions, plot_data["label"], rotation=15, ha="right")
    axis.set(
        title="Within-800m price association across model specifications",
        ylabel="Estimated price difference (%)",
        xlabel="",
    )
    axis.spines[["top", "right"]].set_visible(False)
    axis.grid(axis="y", alpha=0.25)
    effect_plot_path.parent.mkdir(parents=True, exist_ok=True)
    figure.tight_layout()
    figure.savefig(effect_plot_path, dpi=180, bbox_inches="tight")
    plt.close(figure)

    preferred = main_effects.loc[main_effects["model_id"].eq("m4_preferred")].iloc[0]
    audit = {
        "schema_version": "1.0.0",
        "generated_utc": datetime.now(UTC).replace(microsecond=0).isoformat(),
        "outcome": "log_sale_price",
        "primary_exposure": "within_800m_station",
        "standard_errors": "clustered by 2021 LSOA",
        "confidence_level": 0.95,
        "models": summary.to_dict("records"),
        "diagnostics": diagnostics,
        "preferred_estimate": {
            "coefficient": float(preferred["coefficient"]),
            "clustered_standard_error": float(preferred["clustered_standard_error"]),
            "percentage_effect": float(preferred["percentage_effect"]),
            "percentage_effect_ci_low": float(preferred["percentage_effect_ci_low"]),
            "percentage_effect_ci_high": float(preferred["percentage_effect_ci_high"]),
            "p_value": float(preferred["p_value"]),
        },
        "interpretation_rule": (
            "All coefficients are conditional associations. The baseline design does not "
            "establish that transport accessibility caused the price difference."
        ),
        "outputs": {
            "coefficients": coefficients_path.as_posix(),
            "model_summary": summary_path.as_posix(),
            "main_effects": main_effects_path.as_posix(),
            "effect_plot": effect_plot_path.as_posix(),
        },
    }
    audit_path.write_text(json.dumps(audit, indent=2) + "\n", encoding="utf-8")
    return audit


def run_estimation(
    dataset_path: Path,
    coefficients_path: Path,
    summary_path: Path,
    main_effects_path: Path,
    effect_plot_path: Path,
    audit_path: Path,
) -> dict[str, Any]:
    """Load the base dataset, estimate models, and write all outputs."""
    columns = [
        "log_sale_price",
        "within_800m_station",
        "property_type",
        "new_build",
        "tenure",
        "transaction_month",
        "lsoa21_code",
        "base_model_sample",
    ]
    frame = pd.read_parquet(dataset_path, columns=columns)
    results, diagnostics = estimate_models(frame)
    audit = write_model_outputs(
        results,
        diagnostics,
        coefficients_path,
        summary_path,
        main_effects_path,
        effect_plot_path,
        audit_path,
    )
    audit["input"] = dataset_path.as_posix()
    audit_path.write_text(json.dumps(audit, indent=2) + "\n", encoding="utf-8")
    return audit
