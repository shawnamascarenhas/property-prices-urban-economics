"""Tests for Phase 7 descriptive summaries."""

from __future__ import annotations

import pandas as pd

from urban_property.descriptive_analysis import DISTANCE_ORDER, summarise


def test_summarise_produces_reconciled_tables() -> None:
    frame = pd.DataFrame(
        {
            "transaction_id": ["a", "b", "c", "d"],
            "transaction_date": pd.to_datetime(
                ["2021-01-01", "2021-02-01", "2022-01-01", "2022-02-01"]
            ),
            "transaction_year": [2021, 2021, 2022, 2022],
            "transaction_month": ["2021-01", "2021-02", "2022-01", "2022-02"],
            "sale_price": [100_000, 200_000, 300_000, 400_000],
            "real_sale_price_2024_gbp": [120_000, 220_000, 310_000, 410_000],
            "distance_to_nearest_station_m": [100.0, 300.0, 600.0, 2200.0],
            "within_800m_station": [True, True, True, False],
            "local_authority_code": ["E09A", "E09A", "E09B", "E09B"],
            "lsoa21_code": ["L1", "L1", "L2", "L2"],
            "property_type": [
                "flat_maisonette",
                "terraced",
                "semi_detached",
                "detached",
            ],
            "new_build": [False, False, True, False],
            "station_distance_band": ["0-250m", "250-500m", "500-800m", "2000m+"],
        }
    )

    tables = summarise(frame)

    assert tables["sample_overview"].loc[0, "transactions"] == 4
    assert tables["sample_overview"].loc[0, "median_nominal_price_gbp"] == 250_000
    assert tables["yearly_market_summary"]["transactions"].sum() == 4
    assert tables["property_type_summary"]["transactions"].sum() == 4
    distance = tables["station_distance_summary"]
    assert distance["station_distance_band"].astype(str).tolist() == DISTANCE_ORDER
    assert distance["transactions"].sum() == 4
    assert len(tables["monthly_market_summary"]) == 4
