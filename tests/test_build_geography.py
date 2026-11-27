"""Tests for the official-postcode geography join."""

from __future__ import annotations

import io
import zipfile
from pathlib import Path

import pandas as pd

from urban_property.build_geography import build_geography


def test_build_geography_retains_only_london(tmp_path: Path) -> None:
    transactions = pd.DataFrame(
        {
            "transaction_id": ["london", "outside", "unmatched"],
            "sale_price": [500_000, 300_000, 400_000],
            "transaction_date": pd.to_datetime(["2024-01-01"] * 3),
            "transaction_year": pd.Series([2024] * 3, dtype="int16"),
            "postcode_join": ["SW1A1AA", "OX11AA", "ZZ11ZZ"],
        }
    )
    transaction_path = tmp_path / "transactions.parquet"
    transactions.to_parquet(transaction_path, index=False)

    lookup = pd.DataFrame(
        {
            "pcds": ["SW1A 1AA", "OX1 1AA"],
            "dointr": ["198001", "198001"],
            "doterm": ["", ""],
            "east1m": [530000.0, 451000.0],
            "north1m": [180000.0, 206000.0],
            "lat": [51.5, 51.75],
            "long": [-0.13, -1.26],
            "lsoa21cd": ["E01000001", "E01000002"],
            "lad26cd": ["E09000033", "E07000178"],
            "rgn26cd": ["E12000007", "E12000008"],
        }
    )
    buffer = io.StringIO()
    lookup.to_csv(buffer, index=False)
    archive_path = tmp_path / "onspd.zip"
    with zipfile.ZipFile(archive_path, "w") as archive:
        archive.writestr("Data/multi_csv/ONSPD_TEST_UK_SW.csv", buffer.getvalue())

    output = tmp_path / "london.parquet"
    audit_path = tmp_path / "audit.json"
    map_path = tmp_path / "map.png"
    unmatched_path = tmp_path / "unmatched.csv"
    audit = build_geography(
        transaction_path,
        archive_path,
        output,
        audit_path,
        map_path,
        unmatched_path,
    )

    result = pd.read_parquet(output)
    assert result["transaction_id"].tolist() == ["london"]
    assert result["local_authority_code"].tolist() == ["E09000033"]
    assert result["easting"].tolist() == [530000.0]
    assert audit["totals"]["matched_postcode"] == 2
    assert audit["totals"]["unmatched_postcode"] == 1
    assert audit["totals"]["matched_outside_greater_london"] == 1
    assert audit["output_rows"] == 1
    assert map_path.is_file()
    unmatched = pd.read_csv(unmatched_path)
    assert unmatched.to_dict("records") == [
        {"postcode_join": "ZZ11ZZ", "transaction_count": 1}
    ]
