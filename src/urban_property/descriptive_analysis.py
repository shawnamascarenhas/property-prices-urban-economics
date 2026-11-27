"""Produce reproducible descriptive tables, charts, and spatial figures."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

DISTANCE_ORDER = [
    "0-250m",
    "250-500m",
    "500-800m",
    "800-1200m",
    "1200-2000m",
    "2000m+",
]
PROPERTY_ORDER = ["flat_maisonette", "terraced", "semi_detached", "detached"]
PROPERTY_LABELS = {
    "flat_maisonette": "Flat / maisonette",
    "terraced": "Terraced",
    "semi_detached": "Semi-detached",
    "detached": "Detached",
}
BLUE = "#28658B"
ORANGE = "#D0782A"


def configure_style() -> None:
    """Apply a restrained, consistent visual style."""
    sns.set_theme(style="whitegrid", context="notebook")
    plt.rcParams.update(
        {
            "figure.dpi": 120,
            "savefig.dpi": 180,
            "axes.titleweight": "bold",
            "axes.spines.top": False,
            "axes.spines.right": False,
        }
    )


def summarise(frame: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """Build the Phase 7 descriptive tables."""
    overview = pd.DataFrame(
        [
            {
                "transactions": len(frame),
                "start_date": frame["transaction_date"].min().date().isoformat(),
                "end_date": frame["transaction_date"].max().date().isoformat(),
                "median_nominal_price_gbp": frame["sale_price"].median(),
                "median_real_2024_price_gbp": frame[
                    "real_sale_price_2024_gbp"
                ].median(),
                "median_station_distance_m": frame[
                    "distance_to_nearest_station_m"
                ].median(),
                "share_within_800m": frame["within_800m_station"].mean(),
                "local_authorities": frame["local_authority_code"].nunique(),
                "lsoas": frame["lsoa21_code"].nunique(),
            }
        ]
    )
    yearly = (
        frame.groupby("transaction_year", observed=True)
        .agg(
            transactions=("transaction_id", "size"),
            median_nominal_price_gbp=("sale_price", "median"),
            mean_nominal_price_gbp=("sale_price", "mean"),
            median_real_2024_price_gbp=("real_sale_price_2024_gbp", "median"),
            median_station_distance_m=("distance_to_nearest_station_m", "median"),
            share_within_800m=("within_800m_station", "mean"),
        )
        .reset_index()
    )
    property_type = (
        frame.groupby("property_type", observed=True)
        .agg(
            transactions=("transaction_id", "size"),
            median_nominal_price_gbp=("sale_price", "median"),
            median_real_2024_price_gbp=("real_sale_price_2024_gbp", "median"),
            median_station_distance_m=("distance_to_nearest_station_m", "median"),
            share_within_800m=("within_800m_station", "mean"),
        )
        .reindex(PROPERTY_ORDER)
        .reset_index()
    )
    frame = frame.copy()
    frame["station_distance_band"] = pd.Categorical(
        frame["station_distance_band"], categories=DISTANCE_ORDER, ordered=True
    )
    distance = (
        frame.groupby("station_distance_band", observed=False)
        .agg(
            transactions=("transaction_id", "size"),
            median_nominal_price_gbp=("sale_price", "median"),
            median_real_2024_price_gbp=("real_sale_price_2024_gbp", "median"),
            flats_share=("property_type", lambda values: values.eq("flat_maisonette").mean()),
            new_build_share=("new_build", "mean"),
        )
        .reset_index()
    )
    authority = (
        frame.groupby("local_authority_code", observed=True)
        .agg(
            transactions=("transaction_id", "size"),
            median_nominal_price_gbp=("sale_price", "median"),
            median_real_2024_price_gbp=("real_sale_price_2024_gbp", "median"),
            median_station_distance_m=("distance_to_nearest_station_m", "median"),
            share_within_800m=("within_800m_station", "mean"),
        )
        .reset_index()
        .sort_values("median_nominal_price_gbp", ascending=False)
    )
    monthly = (
        frame.groupby("transaction_month", observed=True)
        .agg(
            transactions=("transaction_id", "size"),
            median_nominal_price_gbp=("sale_price", "median"),
            median_real_2024_price_gbp=("real_sale_price_2024_gbp", "median"),
        )
        .reset_index()
    )
    monthly["month"] = pd.to_datetime(monthly["transaction_month"])
    return {
        "sample_overview": overview,
        "yearly_market_summary": yearly,
        "property_type_summary": property_type,
        "station_distance_summary": distance,
        "local_authority_summary": authority,
        "monthly_market_summary": monthly,
    }


def save_figure(figure: plt.Figure, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    figure.tight_layout()
    figure.savefig(path, bbox_inches="tight")
    plt.close(figure)


def plot_monthly_prices(monthly: pd.DataFrame, path: Path) -> None:
    figure, axis = plt.subplots(figsize=(10, 5.5))
    axis.plot(
        monthly["month"],
        monthly["median_nominal_price_gbp"] / 1_000,
        color=BLUE,
        linewidth=2,
        label="Nominal median",
    )
    axis.plot(
        monthly["month"],
        monthly["median_real_2024_price_gbp"] / 1_000,
        color=ORANGE,
        linewidth=2,
        label="Real median (2024 GBP)",
    )
    axis.set(title="Greater London median residential sale price", ylabel="£ thousands", xlabel="")
    axis.legend(frameon=False)
    save_figure(figure, path)


def plot_price_distribution(frame: pd.DataFrame, path: Path) -> None:
    figure, axis = plt.subplots(figsize=(9, 5.5))
    sns.histplot(frame["sale_price"] / 1_000, bins=80, color=BLUE, ax=axis)
    median = frame["sale_price"].median() / 1_000
    axis.axvline(median, color=ORANGE, linestyle="--", linewidth=2, label=f"Median: £{median:,.0f}k")
    axis.set(title="Distribution of nominal transaction prices", xlabel="Sale price (£ thousands)", ylabel="Transactions")
    axis.legend(frameon=False)
    save_figure(figure, path)


def plot_property_prices(summary: pd.DataFrame, path: Path) -> None:
    plot_data = summary.copy()
    plot_data["label"] = plot_data["property_type"].map(PROPERTY_LABELS)
    plot_data["median_price_thousands"] = (
        plot_data["median_nominal_price_gbp"] / 1_000
    )
    figure, axis = plt.subplots(figsize=(8.5, 5.5))
    sns.barplot(
        data=plot_data,
        x="label",
        y="median_price_thousands",
        color=BLUE,
        ax=axis,
    )
    axis.set(title="Median sale price by property type", xlabel="", ylabel="Median price (£ thousands)")
    axis.tick_params(axis="x", rotation=15)
    save_figure(figure, path)


def plot_distance_summary(summary: pd.DataFrame, path: Path) -> None:
    figure, axes = plt.subplots(1, 2, figsize=(12, 5.2))
    axes[0].bar(summary["station_distance_band"].astype(str), summary["transactions"], color=BLUE)
    axes[0].set(title="Transactions by nearest-station distance", xlabel="Distance band", ylabel="Transactions")
    axes[1].bar(
        summary["station_distance_band"].astype(str),
        summary["median_nominal_price_gbp"] / 1_000,
        color=ORANGE,
    )
    axes[1].set(title="Unadjusted median price by distance", xlabel="Distance band", ylabel="Median price (£ thousands)")
    for axis in axes:
        axis.tick_params(axis="x", rotation=30)
    save_figure(figure, path)


def plot_spatial_prices(frame: pd.DataFrame, path: Path) -> None:
    sample = frame.sample(min(100_000, len(frame)), random_state=42)
    figure, axis = plt.subplots(figsize=(8, 8))
    artist = axis.hexbin(
        sample["easting"],
        sample["northing"],
        C=sample["log_sale_price"],
        reduce_C_function=np.median,
        gridsize=75,
        mincnt=3,
        cmap="viridis",
    )
    colourbar = figure.colorbar(artist, ax=axis, shrink=0.78)
    colourbar.set_label("Median log sale price")
    axis.set(
        title="Spatial pattern of residential sale prices",
        xlabel="British National Grid easting (m)",
        ylabel="British National Grid northing (m)",
        aspect="equal",
    )
    save_figure(figure, path)


def run_descriptive_analysis(
    dataset_path: Path,
    tables_dir: Path,
    figures_dir: Path,
    audit_path: Path,
) -> dict[str, Any]:
    """Generate all Phase 7 descriptive outputs and their manifest."""
    configure_style()
    frame = pd.read_parquet(dataset_path)
    summaries = summarise(frame)
    tables_dir.mkdir(parents=True, exist_ok=True)
    table_paths: dict[str, str] = {}
    for name, table in summaries.items():
        path = tables_dir / f"{name}.csv"
        table.to_csv(path, index=False)
        table_paths[name] = path.as_posix()

    figure_paths = {
        "monthly_prices": figures_dir / "monthly_median_prices.png",
        "price_distribution": figures_dir / "nominal_price_distribution.png",
        "property_prices": figures_dir / "median_price_by_property_type.png",
        "distance_summary": figures_dir / "station_distance_descriptives.png",
        "spatial_prices": figures_dir / "spatial_price_pattern.png",
    }
    plot_monthly_prices(summaries["monthly_market_summary"], figure_paths["monthly_prices"])
    plot_price_distribution(frame, figure_paths["price_distribution"])
    plot_property_prices(summaries["property_type_summary"], figure_paths["property_prices"])
    plot_distance_summary(summaries["station_distance_summary"], figure_paths["distance_summary"])
    plot_spatial_prices(frame, figure_paths["spatial_prices"])

    overview = summaries["sample_overview"].iloc[0]
    audit = {
        "schema_version": "1.0.0",
        "generated_utc": datetime.now(UTC).replace(microsecond=0).isoformat(),
        "input": dataset_path.as_posix(),
        "input_rows": len(frame),
        "tables": table_paths,
        "figures": {name: path.as_posix() for name, path in figure_paths.items()},
        "headline_descriptives": {
            "median_nominal_price_gbp": float(overview["median_nominal_price_gbp"]),
            "median_real_2024_price_gbp": float(overview["median_real_2024_price_gbp"]),
            "median_station_distance_m": float(overview["median_station_distance_m"]),
            "share_within_800m": float(overview["share_within_800m"]),
        },
        "interpretation_rule": (
            "All outputs are descriptive and unadjusted; distance-band price differences "
            "must not be interpreted as transport effects."
        ),
    }
    audit_path.parent.mkdir(parents=True, exist_ok=True)
    audit_path.write_text(json.dumps(audit, indent=2) + "\n", encoding="utf-8")
    return audit
