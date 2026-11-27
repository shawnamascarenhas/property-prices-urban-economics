"""Construct transaction-level rail accessibility measures from NaPTAN."""

from __future__ import annotations

import json
import re
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
from scipy.spatial import cKDTree

RAIL_STOP_TYPES = {"RSE": "rail", "TMU": "metro_or_dlr"}
TRAM_ATCO_PREFIX = "4900ZZCR"


def normalise_station_name(value: str) -> str:
    """Create a stable station-complex key from a published access-point name."""
    text = value.casefold().replace("&", " and ")
    text = re.sub(r"\b(rail|underground|tube|dlr)\b", " ", text)
    text = re.sub(r"\b(station|stop)\b", " ", text)
    text = re.sub(r"[^a-z0-9]+", " ", text)
    return " ".join(text.split())


def build_station_layer(naptan_path: Path) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Filter access points and aggregate entrances to station complexes."""
    raw = pd.read_csv(
        naptan_path,
        usecols=[
            "ATCOCode",
            "CommonName",
            "Easting",
            "Northing",
            "Longitude",
            "Latitude",
            "StopType",
            "Status",
        ],
        dtype={
            "ATCOCode": "string",
            "CommonName": "string",
            "StopType": "string",
            "Status": "string",
        },
    )
    for column in ["Easting", "Northing", "Longitude", "Latitude"]:
        raw[column] = pd.to_numeric(raw[column], errors="coerce")

    rail_type = raw["StopType"].isin(RAIL_STOP_TYPES)
    active = raw["Status"].str.lower().eq("active")
    tram = raw["ATCOCode"].str.startswith(TRAM_ATCO_PREFIX, na=False)
    coordinates = raw[["Easting", "Northing", "Longitude", "Latitude"]].notna().all(
        axis=1
    )
    selected = raw.loc[rail_type & active & ~tram & coordinates].copy()
    selected["station_key"] = selected["CommonName"].map(normalise_station_name)
    selected = selected.loc[selected["station_key"].ne("")]
    selected["mode"] = selected["StopType"].map(RAIL_STOP_TYPES)

    def joined_unique(values: pd.Series) -> str:
        return "|".join(sorted(set(values.dropna().astype(str))))

    stations = (
        selected.groupby("station_key", as_index=False)
        .agg(
            station_name=("CommonName", lambda values: min(values.astype(str), key=len)),
            easting=("Easting", "median"),
            northing=("Northing", "median"),
            longitude=("Longitude", "median"),
            latitude=("Latitude", "median"),
            modes=("mode", joined_unique),
            access_point_count=("ATCOCode", "nunique"),
            access_point_ids=("ATCOCode", joined_unique),
        )
        .sort_values("station_key")
        .reset_index(drop=True)
    )
    stations.insert(
        0,
        "station_id",
        [f"station_{number:04d}" for number in range(1, len(stations) + 1)],
    )
    audit = {
        "raw_access_points": len(raw),
        "rail_or_metro_access_points": int(rail_type.sum()),
        "inactive_access_points_excluded": int((rail_type & ~active).sum()),
        "tram_access_points_excluded": int((rail_type & active & tram).sum()),
        "missing_coordinate_access_points_excluded": int(
            (rail_type & active & ~tram & ~coordinates).sum()
        ),
        "selected_access_points": len(selected),
        "station_complexes": len(stations),
        "rail_only_complexes": int(stations["modes"].eq("rail").sum()),
        "metro_or_dlr_only_complexes": int(stations["modes"].eq("metro_or_dlr").sum()),
        "interchange_complexes": int(stations["modes"].str.contains(r"\|").sum()),
    }
    return stations, audit


def distance_band(distances: np.ndarray) -> pd.Categorical:
    """Return the preregistered nearest-station distance bands."""
    return pd.cut(
        distances,
        bins=[0, 250, 500, 800, 1_200, 2_000, np.inf],
        labels=["0-250m", "250-500m", "500-800m", "800-1200m", "1200-2000m", "2000m+"],
        include_lowest=True,
        right=False,
    )


def add_transport_features(frame: pd.DataFrame, stations: pd.DataFrame) -> pd.DataFrame:
    """Calculate nearest-station and station-density features."""
    station_coordinates = stations[["easting", "northing"]].to_numpy(dtype="float64")
    transaction_coordinates = frame[["easting", "northing"]].to_numpy(dtype="float64")
    tree = cKDTree(station_coordinates)
    distances, indices = tree.query(transaction_coordinates, k=1, workers=-1)
    nearest = stations.iloc[indices].reset_index(drop=True)

    result = frame.reset_index(drop=True).copy()
    result["nearest_station_id"] = nearest["station_id"]
    result["nearest_station_name"] = nearest["station_name"]
    result["nearest_station_modes"] = nearest["modes"]
    stored_distances = distances.round(2)
    result["distance_to_nearest_station_m"] = stored_distances
    result["log_distance_to_nearest_station"] = np.log1p(stored_distances)
    for radius in [250, 400, 500, 800, 1_000, 2_000]:
        result[f"within_{radius}m_station"] = distances <= radius
    result["stations_within_500m"] = tree.query_ball_point(
        transaction_coordinates, r=500, return_length=True, workers=-1
    ).astype("int16")
    result["stations_within_1000m"] = tree.query_ball_point(
        transaction_coordinates, r=1_000, return_length=True, workers=-1
    ).astype("int16")
    result["station_distance_band"] = distance_band(distances)
    return result


def build_transport_features(
    transactions_path: Path,
    naptan_path: Path,
    output_path: Path,
    stations_path: Path,
    audit_path: Path,
) -> dict[str, Any]:
    """Build the station layer and enrich London transactions in row groups."""
    stations, station_audit = build_station_layer(naptan_path)
    stations_path.parent.mkdir(parents=True, exist_ok=True)
    stations.to_parquet(stations_path, index=False, compression="zstd")

    parquet = pq.ParquetFile(transactions_path)
    temporary = output_path.with_suffix(output_path.suffix + ".part")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    if temporary.exists():
        temporary.unlink()
    writer: pq.ParquetWriter | None = None
    distance_parts: list[np.ndarray] = []
    within_counts = {radius: 0 for radius in [250, 400, 500, 800, 1_000, 2_000]}
    total_rows = 0
    try:
        for row_group in range(parquet.metadata.num_row_groups):
            frame = parquet.read_row_group(row_group).to_pandas()
            output = add_transport_features(frame, stations)
            distances = output["distance_to_nearest_station_m"].to_numpy()
            distance_parts.append(distances)
            total_rows += len(output)
            for radius in within_counts:
                within_counts[radius] += int(output[f"within_{radius}m_station"].sum())
            table = pa.Table.from_pandas(output, preserve_index=False)
            if writer is None:
                writer = pq.ParquetWriter(
                    temporary,
                    table.schema,
                    compression="zstd",
                    use_dictionary=True,
                )
            writer.write_table(table)
            print(
                f"Processed row group {row_group + 1}/{parquet.metadata.num_row_groups}",
                flush=True,
            )
    finally:
        if writer is not None:
            writer.close()
    if writer is None:
        raise ValueError("No transport-feature output was produced")
    temporary.replace(output_path)

    all_distances = np.concatenate(distance_parts)
    quantiles = np.quantile(all_distances, [0, 0.25, 0.5, 0.75, 0.95, 0.99, 1])
    audit = {
        "schema_version": "1.0.0",
        "generated_utc": datetime.now(UTC).replace(microsecond=0).isoformat(),
        "inputs": {
            "transactions": transactions_path.as_posix(),
            "naptan": naptan_path.as_posix(),
        },
        "output": output_path.as_posix(),
        "stations_output": stations_path.as_posix(),
        "output_rows": total_rows,
        "output_bytes": output_path.stat().st_size,
        "station_layer": station_audit,
        "distance_metres": {
            key: round(float(value), 2)
            for key, value in zip(
                ["minimum", "p25", "median", "p75", "p95", "p99", "maximum"],
                quantiles,
                strict=True,
            )
        },
        "within_radius": {
            str(radius): {
                "transactions": count,
                "share": count / total_rows,
            }
            for radius, count in within_counts.items()
        },
    }
    audit_path.parent.mkdir(parents=True, exist_ok=True)
    audit_path.write_text(json.dumps(audit, indent=2) + "\n", encoding="utf-8")
    return audit
