"""Tests for rail-station layer and proximity features."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from urban_property.build_transport_features import (
    add_transport_features,
    build_station_layer,
    normalise_station_name,
)


def test_station_layer_deduplicates_entrances_and_excludes_tram(tmp_path: Path) -> None:
    source = pd.DataFrame(
        {
            "ATCOCode": ["4900AAA1", "4900AAA2", "4900ZZCRBAD", "4900BBB1"],
            "CommonName": [
                "Alpha Rail Station",
                "Alpha Underground Station",
                "Tram Stop",
                "Beta Station",
            ],
            "Easting": [530000, 530020, 531000, 532000],
            "Northing": [180000, 180020, 181000, 180000],
            "Longitude": [-0.1, -0.099, -0.08, -0.07],
            "Latitude": [51.5, 51.501, 51.49, 51.5],
            "StopType": ["RSE", "TMU", "TMU", "RSE"],
            "Status": ["active", "active", "active", "active"],
        }
    )
    path = tmp_path / "naptan.csv"
    source.to_csv(path, index=False)

    stations, audit = build_station_layer(path)

    assert normalise_station_name("Alpha Underground Station") == "alpha"
    assert stations["station_key"].tolist() == ["alpha", "beta"]
    alpha = stations.loc[stations["station_key"].eq("alpha")].iloc[0]
    assert alpha["modes"] == "metro_or_dlr|rail"
    assert alpha["access_point_count"] == 2
    assert alpha["easting"] == 530010
    assert audit["tram_access_points_excluded"] == 1


def test_add_transport_features_calculates_distance_and_density() -> None:
    stations = pd.DataFrame(
        {
            "station_id": ["station_0001", "station_0002"],
            "station_name": ["Alpha", "Beta"],
            "modes": ["rail", "metro_or_dlr"],
            "easting": [0.0, 1000.0],
            "northing": [0.0, 0.0],
        }
    )
    transactions = pd.DataFrame(
        {"transaction_id": ["x", "y"], "easting": [100.0, 600.0], "northing": [0.0, 0.0]}
    )

    result = add_transport_features(transactions, stations)

    assert result["nearest_station_name"].tolist() == ["Alpha", "Beta"]
    assert result["distance_to_nearest_station_m"].tolist() == [100.0, 400.0]
    assert result["within_250m_station"].tolist() == [True, False]
    assert result["stations_within_1000m"].tolist() == [2, 2]
    assert result["station_distance_band"].astype(str).tolist() == [
        "0-250m",
        "250-500m",
    ]
