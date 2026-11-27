"""Clean HM Land Registry Price Paid Data into an analysis-ready Parquet file."""

from __future__ import annotations

import json
from collections.abc import Iterable
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

HMLR_COLUMNS = [
    "transaction_id",
    "sale_price",
    "transaction_date",
    "postcode",
    "property_type_code",
    "new_build_code",
    "tenure_code",
    "paon",
    "saon",
    "street",
    "locality",
    "town_city",
    "district",
    "county",
    "category_code",
    "record_status",
]

OUTPUT_COLUMNS = [
    "transaction_id",
    "sale_price",
    "transaction_date",
    "transaction_year",
    "transaction_month",
    "postcode",
    "postcode_join",
    "property_type",
    "new_build",
    "tenure",
    "paon",
    "saon",
    "street",
    "locality",
    "town_city",
    "district",
    "county",
    "category",
    "source_file",
]

PROPERTY_TYPES = {
    "D": "detached",
    "S": "semi_detached",
    "T": "terraced",
    "F": "flat_maisonette",
}
NEW_BUILD = {"Y": True, "N": False}
TENURE = {"F": "freehold", "L": "leasehold"}


def normalise_postcode(series: pd.Series) -> pd.Series:
    """Return uppercase postcodes without whitespace for deterministic joins."""
    return (
        series.astype("string")
        .str.upper()
        .str.replace(r"\s+", "", regex=True)
        .replace("", pd.NA)
    )


def read_chunks(path: Path, chunk_size: int) -> Iterable[pd.DataFrame]:
    """Stream a headerless annual HMLR CSV with stable string types."""
    return pd.read_csv(
        path,
        header=None,
        names=HMLR_COLUMNS,
        dtype="string",
        chunksize=chunk_size,
        keep_default_na=False,
        na_values=[],
    )


def base_quality_frame(frame: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, int]]:
    """Parse fields and apply non-outlier eligibility rules."""
    work = frame.copy()
    raw_rows = len(work)
    work["sale_price"] = pd.to_numeric(work["sale_price"], errors="coerce")
    work["transaction_date"] = pd.to_datetime(
        work["transaction_date"].str.slice(0, 10), errors="coerce"
    )
    work["postcode_join"] = normalise_postcode(work["postcode"])

    valid_price = work["sale_price"].gt(0) & work["sale_price"].notna()
    valid_date = work["transaction_date"].notna()
    valid_postcode = work["postcode_join"].notna()
    standard_category = work["category_code"].eq("A")
    residential_type = work["property_type_code"].isin(PROPERTY_TYPES)
    recognised_new_build = work["new_build_code"].isin(NEW_BUILD)
    recognised_tenure = work["tenure_code"].isin(TENURE)

    eligible = (
        valid_price
        & valid_date
        & valid_postcode
        & standard_category
        & residential_type
        & recognised_new_build
        & recognised_tenure
    )
    audit = {
        "raw_rows": raw_rows,
        "invalid_or_nonpositive_price": int((~valid_price).sum()),
        "invalid_date": int((~valid_date).sum()),
        "blank_postcode": int((~valid_postcode).sum()),
        "nonstandard_category": int((~standard_category).sum()),
        "nonresidential_or_other_property_type": int((~residential_type).sum()),
        "unrecognised_new_build_code": int((~recognised_new_build).sum()),
        "unrecognised_tenure_code": int((~recognised_tenure).sum()),
        "base_eligible_rows": int(eligible.sum()),
    }
    return work.loc[eligible].copy(), audit


def merge_counts(target: dict[str, int], source: dict[str, int]) -> None:
    """Add integer audit counts into an accumulator."""
    for key, value in source.items():
        target[key] = target.get(key, 0) + int(value)


def calculate_price_bounds(
    inputs: list[Path], chunk_size: int, lower_q: float, upper_q: float
) -> tuple[int, int, dict[str, dict[str, int]]]:
    """Calculate exact empirical price quantiles after base eligibility checks."""
    prices: list[np.ndarray] = []
    audit: dict[str, dict[str, int]] = {}
    for path in inputs:
        counts: dict[str, int] = {}
        for frame in read_chunks(path, chunk_size):
            eligible, chunk_audit = base_quality_frame(frame)
            merge_counts(counts, chunk_audit)
            prices.append(eligible["sale_price"].to_numpy(dtype="int64"))
        audit[path.name] = counts
    if not prices:
        raise ValueError("No input transactions were available for price bounds")
    all_prices = np.concatenate(prices)
    if all_prices.size == 0:
        raise ValueError("No transactions passed the base eligibility rules")
    lower, upper = np.quantile(all_prices, [lower_q, upper_q], method="linear")
    return int(np.ceil(lower)), int(np.floor(upper)), audit


def transform_output(frame: pd.DataFrame, source_file: str) -> pd.DataFrame:
    """Decode source fields and return the stable output schema."""
    result = frame.copy()
    result["sale_price"] = result["sale_price"].astype("int64")
    result["transaction_year"] = result["transaction_date"].dt.year.astype("int16")
    result["transaction_month"] = result["transaction_date"].dt.to_period("M").astype(str)
    result["postcode"] = result["postcode"].str.upper().str.strip()
    result["property_type"] = result["property_type_code"].map(PROPERTY_TYPES)
    result["new_build"] = result["new_build_code"].map(NEW_BUILD).astype("bool")
    result["tenure"] = result["tenure_code"].map(TENURE)
    result["category"] = "standard"
    result["source_file"] = source_file
    return result[OUTPUT_COLUMNS]


def clean_transactions(
    inputs: list[Path],
    output_path: Path,
    audit_path: Path,
    chunk_size: int = 200_000,
    lower_q: float = 0.005,
    upper_q: float = 0.995,
) -> dict[str, Any]:
    """Run the two-pass cleaning pipeline and return its audit record."""
    lower_bound, upper_bound, base_audit = calculate_price_bounds(
        inputs, chunk_size, lower_q, upper_q
    )
    output_path.parent.mkdir(parents=True, exist_ok=True)
    temporary = output_path.with_suffix(output_path.suffix + ".part")
    if temporary.exists():
        temporary.unlink()

    writer: pq.ParquetWriter | None = None
    kept_hashes: set[int] = set()
    file_results: dict[str, dict[str, int]] = {}
    try:
        for path in inputs:
            result = {
                **base_audit[path.name],
                "below_price_bound": 0,
                "above_price_bound": 0,
                "duplicate_transaction_id": 0,
                "output_rows": 0,
            }
            for frame in read_chunks(path, chunk_size):
                eligible, _ = base_quality_frame(frame)
                below = eligible["sale_price"].lt(lower_bound)
                above = eligible["sale_price"].gt(upper_bound)
                result["below_price_bound"] += int(below.sum())
                result["above_price_bound"] += int(above.sum())
                eligible = eligible.loc[~(below | above)].copy()

                hashes = pd.util.hash_pandas_object(
                    eligible["transaction_id"], index=False
                ).to_numpy(dtype="uint64")
                duplicate = np.fromiter(
                    (int(value) in kept_hashes for value in hashes),
                    dtype=bool,
                    count=len(hashes),
                )
                result["duplicate_transaction_id"] += int(duplicate.sum())
                for value in hashes[~duplicate]:
                    kept_hashes.add(int(value))
                eligible = eligible.loc[~duplicate]
                if eligible.empty:
                    continue

                output = transform_output(eligible, path.name)
                table = pa.Table.from_pandas(output, preserve_index=False)
                if writer is None:
                    writer = pq.ParquetWriter(
                        temporary,
                        table.schema,
                        compression="zstd",
                        use_dictionary=True,
                    )
                writer.write_table(table)
                result["output_rows"] += len(output)
            file_results[path.name] = result
    finally:
        if writer is not None:
            writer.close()

    if writer is None or not temporary.exists():
        raise ValueError("Cleaning produced no output rows")
    os_replace(temporary, output_path)

    audit: dict[str, Any] = {
        "schema_version": "1.0.0",
        "generated_utc": datetime.now(UTC).replace(microsecond=0).isoformat(),
        "inputs": [path.as_posix() for path in inputs],
        "output": output_path.as_posix(),
        "output_bytes": output_path.stat().st_size,
        "rules": {
            "category": "A only",
            "property_types": sorted(PROPERTY_TYPES),
            "lower_price_quantile": lower_q,
            "upper_price_quantile": upper_q,
            "lower_price_bound_gbp": lower_bound,
            "upper_price_bound_gbp": upper_bound,
            "duplicate_key": "transaction_id",
        },
        "files": file_results,
        "totals": {
            key: sum(result.get(key, 0) for result in file_results.values())
            for key in next(iter(file_results.values()))
        },
    }
    audit_path.parent.mkdir(parents=True, exist_ok=True)
    audit_path.write_text(json.dumps(audit, indent=2) + "\n", encoding="utf-8")
    return audit


def os_replace(source: Path, destination: Path) -> None:
    """Replace a completed output atomically."""
    import os

    os.replace(source, destination)
