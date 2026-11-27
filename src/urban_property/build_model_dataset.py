"""Assemble the documented base modelling dataset and real-price outcomes."""

from __future__ import annotations

import csv
import json
import re
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

MONTHS = {
    "JAN": 1,
    "FEB": 2,
    "MAR": 3,
    "APR": 4,
    "MAY": 5,
    "JUN": 6,
    "JUL": 7,
    "AUG": 8,
    "SEP": 9,
    "SEPT": 9,
    "OCT": 10,
    "NOV": 11,
    "DEC": 12,
}


def load_cpi_series(path: Path, reference_year: int = 2024) -> tuple[pd.DataFrame, float, dict[str, Any]]:
    """Parse the official ONS D7BT CSV into monthly index observations."""
    metadata: dict[str, str] = {}
    monthly: list[dict[str, Any]] = []
    annual: dict[int, float] = {}
    with path.open(encoding="utf-8-sig", newline="") as stream:
        for row in csv.reader(stream):
            if len(row) < 2:
                continue
            period, value = row[0].strip(), row[1].strip()
            if period in {"Title", "CDID", "Source dataset ID", "Unit", "Release date"}:
                metadata[period] = value
            if period.isdigit() and len(period) == 4:
                try:
                    annual[int(period)] = float(value)
                except ValueError:
                    pass
            match = re.fullmatch(r"(\d{4}) ([A-Z]{3,4})", period)
            if match and match.group(2) in MONTHS:
                try:
                    index_value = float(value)
                except ValueError:
                    continue
                year = int(match.group(1))
                month = MONTHS[match.group(2)]
                monthly.append(
                    {
                        "transaction_month": f"{year:04d}-{month:02d}",
                        "cpi_index": index_value,
                    }
                )
    if metadata.get("CDID") != "D7BT":
        raise ValueError("Expected ONS CPI series D7BT")
    if reference_year not in annual:
        raise ValueError(f"CPI annual reference year {reference_year} is unavailable")
    cpi = pd.DataFrame(monthly).drop_duplicates("transaction_month", keep="last")
    cpi = cpi.sort_values("transaction_month").reset_index(drop=True)
    audit = {
        "series_id": metadata["CDID"],
        "title": metadata.get("Title"),
        "unit": metadata.get("Unit"),
        "release_date": metadata.get("Release date"),
        "monthly_rows": len(cpi),
        "study_period_months": int(
            cpi["transaction_month"].between("2021-01", "2025-12").sum()
        ),
        "reference_year": reference_year,
        "reference_index": annual[reference_year],
    }
    return cpi, annual[reference_year], audit


def add_model_variables(
    frame: pd.DataFrame, cpi: pd.DataFrame, reference_index: float
) -> pd.DataFrame:
    """Add time controls, nominal and real outcomes, and sample flags."""
    result = frame.copy()
    result = result.merge(cpi, on="transaction_month", how="left", validate="many_to_one")
    if result["cpi_index"].isna().any():
        missing = sorted(result.loc[result["cpi_index"].isna(), "transaction_month"].unique())
        raise ValueError(f"CPI is missing transaction months: {missing}")
    result["log_sale_price"] = np.log(result["sale_price"].astype("float64"))
    result["real_sale_price_2024_gbp"] = (
        result["sale_price"] * reference_index / result["cpi_index"]
    ).round(2)
    result["log_real_sale_price"] = np.log(result["real_sale_price_2024_gbp"])
    dates = pd.to_datetime(result["transaction_date"])
    result["transaction_quarter"] = dates.dt.to_period("Q").astype(str)
    result["transaction_year_month_index"] = (
        (dates.dt.year - 2021) * 12 + dates.dt.month - 1
    ).astype("int16")
    result["has_core_property_controls"] = (
        result[["property_type", "new_build", "tenure"]].notna().all(axis=1)
    )
    result["has_location_controls"] = result[
        ["local_authority_code", "lsoa21_code"]
    ].notna().all(axis=1)
    result["has_transport_features"] = result[
        ["distance_to_nearest_station_m", "within_800m_station"]
    ].notna().all(axis=1)
    result["has_epc_controls"] = False
    result["base_model_sample"] = (
        result["has_core_property_controls"]
        & result["has_location_controls"]
        & result["has_transport_features"]
        & result["log_sale_price"].notna()
    )
    return result


def build_model_dataset(
    transactions_path: Path,
    cpi_path: Path,
    output_path: Path,
    audit_path: Path,
    reference_year: int = 2024,
) -> dict[str, Any]:
    """Create the base model dataset in row groups and write an audit."""
    cpi, reference_index, cpi_audit = load_cpi_series(cpi_path, reference_year)
    parquet = pq.ParquetFile(transactions_path)
    temporary = output_path.with_suffix(output_path.suffix + ".part")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    if temporary.exists():
        temporary.unlink()
    writer: pq.ParquetWriter | None = None
    totals = {
        "input_rows": 0,
        "base_model_sample_rows": 0,
        "rows_with_epc_controls": 0,
        "missing_cpi_rows": 0,
    }
    nominal_min = np.inf
    nominal_max = -np.inf
    real_min = np.inf
    real_max = -np.inf
    try:
        for row_group in range(parquet.metadata.num_row_groups):
            frame = parquet.read_row_group(row_group).to_pandas()
            output = add_model_variables(frame, cpi, reference_index)
            totals["input_rows"] += len(output)
            totals["base_model_sample_rows"] += int(output["base_model_sample"].sum())
            totals["rows_with_epc_controls"] += int(output["has_epc_controls"].sum())
            totals["missing_cpi_rows"] += int(output["cpi_index"].isna().sum())
            nominal_min = min(nominal_min, float(output["sale_price"].min()))
            nominal_max = max(nominal_max, float(output["sale_price"].max()))
            real_min = min(real_min, float(output["real_sale_price_2024_gbp"].min()))
            real_max = max(real_max, float(output["real_sale_price_2024_gbp"].max()))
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
        raise ValueError("No model-dataset output was produced")
    temporary.replace(output_path)

    audit = {
        "schema_version": "1.0.0",
        "generated_utc": datetime.now(UTC).replace(microsecond=0).isoformat(),
        "inputs": {
            "transactions": transactions_path.as_posix(),
            "cpi": cpi_path.as_posix(),
        },
        "output": output_path.as_posix(),
        "output_bytes": output_path.stat().st_size,
        "cpi": cpi_audit,
        "real_price_definition": (
            f"nominal sale price multiplied by {reference_index} and divided by "
            "the transaction-month D7BT CPI index"
        ),
        "totals": totals,
        "price_ranges": {
            "nominal_gbp": {"minimum": nominal_min, "maximum": nominal_max},
            "real_2024_gbp": {"minimum": real_min, "maximum": real_max},
        },
        "epc_status": (
            "Not joined: authenticated domestic EPC bulk archive has not been supplied. "
            "The base model sample uses property type, new-build status and tenure."
        ),
    }
    audit_path.parent.mkdir(parents=True, exist_ok=True)
    audit_path.write_text(json.dumps(audit, indent=2) + "\n", encoding="utf-8")
    return audit
