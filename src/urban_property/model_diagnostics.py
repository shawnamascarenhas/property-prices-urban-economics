"""Diagnostics for the preferred two-way fixed-effect hedonic model."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats
from scipy.spatial import cKDTree

from urban_property.estimate_models import absorb_two_way, core_design


def variance_inflation_factors(x: np.ndarray, names: list[str]) -> pd.DataFrame:
    """Calculate VIFs from auxiliary regressions without materialising dummies."""
    rows = []
    for index, name in enumerate(names):
        target = x[:, index]
        others = np.delete(x, index, axis=1)
        fitted = others @ np.linalg.lstsq(others, target, rcond=None)[0]
        denominator = float(((target - target.mean()) ** 2).sum())
        r_squared = 1 - float(((target - fitted) ** 2).sum()) / denominator
        rows.append({"term": name, "vif": 1 / max(1 - r_squared, 1e-12)})
    return pd.DataFrame(rows)


def moran_knn(
    values: np.ndarray,
    coordinates: np.ndarray,
    neighbours: int = 8,
    permutations: int = 499,
    seed: int = 42,
) -> dict[str, float | int]:
    """Calculate row-standardised k-nearest-neighbour Moran's I."""
    z = values.astype(float) - float(np.mean(values))
    neighbour_index = cKDTree(coordinates).query(coordinates, k=neighbours + 1)[1][:, 1:]
    denominator = float(z @ z)

    def statistic(vector: np.ndarray) -> float:
        return float(np.sum(vector[:, None] * vector[neighbour_index]) / neighbours / denominator)

    observed = statistic(z)
    rng = np.random.default_rng(seed)
    simulated = np.array([statistic(rng.permutation(z)) for _ in range(permutations)])
    p_value = (1 + np.count_nonzero(np.abs(simulated) >= abs(observed))) / (
        permutations + 1
    )
    return {
        "moran_i": observed,
        "permutation_p_value_two_sided": float(p_value),
        "neighbours": neighbours,
        "permutations": permutations,
    }


def _auxiliary_lm(response: np.ndarray, design: np.ndarray) -> tuple[float, float]:
    augmented = np.column_stack([np.ones(len(response)), design])
    residual = response - augmented @ np.linalg.lstsq(augmented, response, rcond=None)[0]
    tss = float(((response - response.mean()) ** 2).sum())
    r_squared = 1 - float(residual @ residual) / tss
    statistic = len(response) * r_squared
    return statistic, float(stats.chi2.sf(statistic, design.shape[1]))


def preferred_model_arrays(frame: pd.DataFrame) -> dict[str, Any]:
    """Recreate the exact preferred-model sample and within transformation."""
    sample = frame.loc[frame["base_model_sample"]].reset_index(drop=True)
    design = core_design(sample)
    lsoa_codes, lsoas = pd.factorize(sample["lsoa21_code"], sort=True)
    month_codes, months = pd.factorize(sample["transaction_month"], sort=True)
    combined = np.column_stack(
        [sample["log_sale_price"].to_numpy(dtype=float), design.to_numpy(dtype=float)]
    )
    absorbed, iterations, final_change = absorb_two_way(
        combined, lsoa_codes, month_codes
    )
    y = absorbed[:, 0]
    x = absorbed[:, 1:]
    beta = np.linalg.lstsq(x, y, rcond=None)[0]
    fitted = x @ beta
    residual = y - fitted
    return {
        "sample": sample,
        "design": design,
        "x": x,
        "y": y,
        "beta": beta,
        "fitted": fitted,
        "residual": residual,
        "lsoa_codes": lsoa_codes,
        "lsoas": lsoas,
        "months": months,
        "iterations": iterations,
        "final_change": final_change,
    }


def run_diagnostics(dataset_path: Path, output_root: Path) -> dict[str, Any]:
    """Run Phase 10 diagnostics and write tables, figures, and an audit record."""
    frame = pd.read_parquet(dataset_path)
    result = preferred_model_arrays(frame)
    sample = result["sample"]
    x, y = result["x"], result["y"]
    fitted, residual = result["fitted"], result["residual"]
    names = result["design"].columns.tolist()
    table_dir = output_root / "tables" / "diagnostics"
    figure_dir = output_root / "figures" / "diagnostics"
    model_dir = output_root / "models"
    for directory in [table_dir, figure_dir, model_dir]:
        directory.mkdir(parents=True, exist_ok=True)

    assessed = [
        "sale_price", "transaction_date", "postcode", "property_type", "new_build",
        "tenure", "lsoa21_code", "easting", "northing", "latitude", "longitude",
        "distance_to_nearest_station_m", "within_800m_station", "cpi_index",
        "log_sale_price",
    ]
    missing = pd.DataFrame(
        {
            "variable": assessed,
            "missing_rows_full_london_sample": [int(frame[name].isna().sum()) for name in assessed],
            "missing_share_full_london_sample": [float(frame[name].isna().mean()) for name in assessed],
            "missing_rows_model_sample": [int(sample[name].isna().sum()) for name in assessed],
            "missing_share_model_sample": [float(sample[name].isna().mean()) for name in assessed],
        }
    )
    missing.to_csv(table_dir / "missing_data_assessment.csv", index=False)
    coverage = pd.DataFrame(
        [
            {"sample": "Greater London transactions", "rows": len(frame), "share": 1.0},
            {"sample": "Base-model eligible", "rows": int(frame["base_model_sample"].sum()), "share": float(frame["base_model_sample"].mean())},
            {"sample": "EPC-control eligible", "rows": int(frame["has_epc_controls"].sum()), "share": float(frame["has_epc_controls"].mean())},
        ]
    )
    coverage.to_csv(table_dir / "sample_coverage.csv", index=False)

    vif = variance_inflation_factors(x, names)
    vif.to_csv(table_dir / "variance_inflation_factors.csv", index=False)

    bp_design = np.column_stack([fitted, fitted**2])
    bp_stat, bp_p = _auxiliary_lm(residual**2, bp_design)
    reset_design = np.column_stack([x, fitted**2, fitted**3])
    reset_beta = np.linalg.lstsq(reset_design, y, rcond=None)[0]
    reset_residual = y - reset_design @ reset_beta
    rss_restricted = float(residual @ residual)
    rss_unrestricted = float(reset_residual @ reset_residual)
    reset_f = ((rss_restricted - rss_unrestricted) / 2) / (
        rss_unrestricted / (len(y) - reset_design.shape[1])
    )
    reset_p = float(stats.f.sf(reset_f, 2, len(y) - reset_design.shape[1]))

    xtx_inverse = np.linalg.inv(x.T @ x)
    leverage = np.einsum("ij,jk,ik->i", x, xtx_inverse, x)
    mse = rss_restricted / (len(y) - x.shape[1])
    cooks = (residual**2 / (x.shape[1] * mse)) * leverage / (1 - leverage) ** 2
    influential = pd.DataFrame(
        {
            "transaction_id": sample["transaction_id"],
            "lsoa21_code": sample["lsoa21_code"],
            "sale_price": sample["sale_price"],
            "within_residual": residual,
            "leverage_core_design": leverage,
            "approximate_cooks_distance": cooks,
        }
    ).nlargest(100, "approximate_cooks_distance")
    influential.to_csv(table_dir / "largest_influence_observations.csv", index=False)

    residual_frame = pd.DataFrame(
        {
            "lsoa21_code": sample["lsoa21_code"],
            "residual": residual,
            "easting": sample["easting"],
            "northing": sample["northing"],
            "longitude": sample["longitude"],
            "latitude": sample["latitude"],
        }
    )
    lsoa_residuals = residual_frame.groupby("lsoa21_code", observed=True).agg(
        mean_within_residual=("residual", "mean"),
        mean_absolute_residual=("residual", lambda values: float(np.mean(np.abs(values)))),
        residual_rmse=("residual", lambda values: float(np.sqrt(np.mean(values**2)))),
        transactions=("residual", "size"),
        easting=("easting", "mean"),
        northing=("northing", "mean"),
        longitude=("longitude", "mean"),
        latitude=("latitude", "mean"),
    ).reset_index()
    lsoa_residuals.to_csv(table_dir / "lsoa_residual_summary.csv", index=False)
    spatial_rng = np.random.default_rng(42)
    spatial_indices = spatial_rng.choice(len(residual_frame), size=50_000, replace=False)
    moran = moran_knn(
        residual_frame["residual"].to_numpy()[spatial_indices],
        residual_frame[["easting", "northing"]].to_numpy()[spatial_indices],
    )

    figure, axes = plt.subplots(1, 2, figsize=(12, 4.8))
    axes[0].hist(residual, bins=80, color="#28658B", alpha=0.9)
    axes[0].set(title="Preferred-model within residuals", xlabel="Log-price residual", ylabel="Transactions")
    stats.probplot(residual[::20], dist="norm", plot=axes[1])
    axes[1].set_title("Normal Q–Q plot (systematic 1-in-20 sample)")
    figure.tight_layout()
    figure.savefig(figure_dir / "residual_distribution.png", dpi=180, bbox_inches="tight")
    plt.close(figure)

    figure, axis = plt.subplots(figsize=(8.2, 7.2))
    scatter = axis.scatter(
        lsoa_residuals["longitude"], lsoa_residuals["latitude"],
        c=lsoa_residuals["residual_rmse"], s=8, cmap="viridis",
        vmin=float(lsoa_residuals["residual_rmse"].quantile(0.02)),
        vmax=float(lsoa_residuals["residual_rmse"].quantile(0.98)), linewidths=0,
    )
    figure.colorbar(scatter, ax=axis, label="Within-model residual RMSE")
    axis.set(title="Local unexplained price dispersion", xlabel="Longitude", ylabel="Latitude")
    axis.spines[["top", "right"]].set_visible(False)
    figure.tight_layout()
    figure.savefig(figure_dir / "lsoa_residual_map.png", dpi=180, bbox_inches="tight")
    plt.close(figure)

    diagnostics = pd.DataFrame(
        [
            {"diagnostic": "Breusch-Pagan-style LM", "statistic": bp_stat, "p_value": bp_p, "interpretation": "Squared residuals on fitted value and fitted value squared"},
            {"diagnostic": "RESET-style functional form", "statistic": reset_f, "p_value": reset_p, "interpretation": "Within fitted value squared and cubed; conventional F reference"},
            {"diagnostic": "Transaction residual Moran's I", "statistic": moran["moran_i"], "p_value": moran["permutation_p_value_two_sided"], "interpretation": "Reproducible 50,000-transaction sample; 8-nearest-neighbour, 499-permutation two-sided test"},
        ]
    )
    diagnostics.to_csv(table_dir / "diagnostic_tests.csv", index=False)
    audit = {
        "schema_version": "1.0.0",
        "generated_utc": datetime.now(UTC).replace(microsecond=0).isoformat(),
        "input": dataset_path.as_posix(),
        "observations": len(sample),
        "lsoa_clusters": len(result["lsoas"]),
        "epc_control_eligible_rows": int(frame["has_epc_controls"].sum()),
        "maximum_vif": float(vif["vif"].max()),
        "heteroskedasticity_lm": {"statistic": bp_stat, "p_value": bp_p},
        "functional_form_reset": {"statistic": float(reset_f), "p_value": reset_p},
        "spatial_autocorrelation": moran,
        "spatial_autocorrelation_sample_rows": 50_000,
        "influence": {
            "maximum_approximate_cooks_distance": float(cooks.max()),
            "observations_above_4_over_n": int(np.count_nonzero(cooks > 4 / len(y))),
            "scope": "core within-transformed regressors; fixed-effect leverage excluded",
        },
        "outputs": {
            "tables": table_dir.as_posix(),
            "figures": figure_dir.as_posix(),
        },
        "interpretation_rule": "Diagnostics qualify model reliability but do not establish causality.",
    }
    (model_dir / "diagnostics_audit.json").write_text(
        json.dumps(audit, indent=2) + "\n", encoding="utf-8"
    )
    return audit
