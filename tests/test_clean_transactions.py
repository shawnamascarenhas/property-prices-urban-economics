"""Tests for the HMLR transaction-cleaning pipeline."""

from __future__ import annotations

import csv
import json
from pathlib import Path

import pandas as pd

from urban_property.clean_transactions import clean_transactions


def write_rows(path: Path, rows: list[list[str]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as stream:
        csv.writer(stream).writerows(rows)


def row(
    identifier: str,
    price: str = "500000",
    postcode: str = "SW1A 1AA",
    property_type: str = "F",
    category: str = "A",
) -> list[str]:
    return [
        identifier,
        price,
        "2024-06-15 00:00",
        postcode,
        property_type,
        "N",
        "L",
        "10",
        "FLAT 2",
        "TEST STREET",
        "",
        "LONDON",
        "CITY OF WESTMINSTER",
        "GREATER LONDON",
        category,
        "A",
    ]


def test_clean_transactions_filters_and_decodes(tmp_path: Path) -> None:
    source = tmp_path / "pp-2024.csv"
    write_rows(
        source,
        [
            row("valid"),
            row("duplicate"),
            row("duplicate"),
            row("category-b", category="B"),
            row("other-type", property_type="O"),
            row("blank-postcode", postcode=""),
            row("bad-price", price="0"),
        ],
    )
    output = tmp_path / "clean.parquet"
    audit_path = tmp_path / "audit.json"

    clean_transactions(
        [source], output, audit_path, chunk_size=2, lower_q=0, upper_q=1
    )

    result = pd.read_parquet(output)
    assert result["transaction_id"].tolist() == ["valid", "duplicate"]
    assert result["property_type"].tolist() == ["flat_maisonette"] * 2
    assert result["postcode_join"].tolist() == ["SW1A1AA"] * 2
    assert result["new_build"].tolist() == [False, False]
    assert result["tenure"].tolist() == ["leasehold", "leasehold"]

    audit = json.loads(audit_path.read_text(encoding="utf-8"))
    assert audit["totals"]["raw_rows"] == 7
    assert audit["totals"]["output_rows"] == 2
    assert audit["totals"]["duplicate_transaction_id"] == 1
    assert audit["totals"]["nonstandard_category"] == 1
