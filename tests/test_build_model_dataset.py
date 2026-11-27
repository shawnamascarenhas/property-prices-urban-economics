"""Tests for CPI parsing and base-model variable construction."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from urban_property.build_model_dataset import add_model_variables, load_cpi_series


def test_load_cpi_and_add_model_variables(tmp_path: Path) -> None:
    cpi_path = tmp_path / "cpi.csv"
    cpi_path.write_text(
        '"Title","CPI INDEX 00: ALL ITEMS 2015=100"\n'
        '"CDID","D7BT"\n'
        '"Source dataset ID","MM23"\n'
        '"Unit","Index, base year = 100"\n'
        '"Release date","21-10-2026"\n'
        '"2024","120.0"\n'
        '"2021 JAN","100.0"\n'
        '"2021 FEB","101.0"\n',
        encoding="utf-8",
    )
    cpi, reference_index, audit = load_cpi_series(cpi_path)
    assert reference_index == 120.0
    assert audit["series_id"] == "D7BT"

    frame = pd.DataFrame(
        {
            "sale_price": [100_000, 202_000],
            "transaction_date": pd.to_datetime(["2021-01-15", "2021-02-15"]),
            "transaction_month": ["2021-01", "2021-02"],
            "property_type": ["flat_maisonette", "terraced"],
            "new_build": [False, True],
            "tenure": ["leasehold", "freehold"],
            "local_authority_code": ["E09000001", "E09000002"],
            "lsoa21_code": ["E01000001", "E01000002"],
            "distance_to_nearest_station_m": [100.0, 800.0],
            "within_800m_station": [True, True],
        }
    )
    result = add_model_variables(frame, cpi, reference_index)

    assert result["real_sale_price_2024_gbp"].tolist() == [120_000.0, 240_000.0]
    assert np.allclose(result["log_sale_price"], np.log(frame["sale_price"]))
    assert np.allclose(
        result["log_real_sale_price"], np.log(result["real_sale_price_2024_gbp"])
    )
    assert result["transaction_quarter"].tolist() == ["2021Q1", "2021Q1"]
    assert result["transaction_year_month_index"].tolist() == [0, 1]
    assert result["base_model_sample"].all()
    assert not result["has_epc_controls"].any()
