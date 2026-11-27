"""Attach ONS postcode geography and construct the Greater London sample."""

from __future__ import annotations

import json
import zipfile
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

LOOKUP_SOURCE_COLUMNS = [
    "pcds",
    "dointr",
    "doterm",
    "east1m",
    "north1m",
    "lat",
    "long",
    "lsoa21cd",
    "lad26cd",
    "rgn26cd",
]

LOOKUP_RENAMES = {
    "pcds": "postcode_join",
    "dointr": "postcode_introduction_date",
    "doterm": "postcode_termination_date",
    "east1m": "easting",
    "north1m": "northing",
    "lat": "latitude",
    "long": "longitude",
    "lsoa21cd": "lsoa21_code",
    "lad26cd": "local_authority_code",
    "rgn26cd": "region_code",
}


def normalise_postcode(series: pd.Series) -> pd.Series:
    """Return uppercase postcodes without whitespace."""
    return (
        series.astype("string")
        .str.upper()
        .str.replace(r"\s+", "", regex=True)
        .replace("", pd.NA)
    )


def postcode_csv_members(archive: zipfile.ZipFile) -> list[str]:
    """Return only the partitioned ONSPD CSV files, excluding duplicate bundles."""
    members = [
        name
        for name in archive.namelist()
        if name.startswith("Data/multi_csv/") and name.lower().endswith(".csv")
    ]
    if not members:
        raise ValueError("ONSPD archive has no Data/multi_csv postcode partitions")
    return sorted(members)


def load_postcode_lookup(archive_path: Path) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Load required ONSPD fields from the official partitioned archive."""
    frames: list[pd.DataFrame] = []
    with zipfile.ZipFile(archive_path) as archive:
        members = postcode_csv_members(archive)
        for member in members:
            with archive.open(member) as stream:
                frame = pd.read_csv(
                    stream,
                    usecols=LOOKUP_SOURCE_COLUMNS,
                    dtype={
                        "pcds": "string",
                        "dointr": "string",
                        "doterm": "string",
                        "east1m": "float64",
                        "north1m": "float64",
                        "lat": "float64",
                        "long": "float64",
                        "lsoa21cd": "string",
                        "lad26cd": "string",
                        "rgn26cd": "string",
                    },
                    low_memory=False,
                )
            frames.append(frame)

    lookup = pd.concat(frames, ignore_index=True).rename(columns=LOOKUP_RENAMES)
    lookup["postcode_join"] = normalise_postcode(lookup["postcode_join"])
    blank_postcodes = int(lookup["postcode_join"].isna().sum())
    lookup = lookup.dropna(subset=["postcode_join"])
    duplicate_postcodes = int(lookup["postcode_join"].duplicated().sum())
    lookup = lookup.drop_duplicates("postcode_join", keep="last")
    lookup["is_greater_london"] = lookup["local_authority_code"].str.startswith(
        "E09", na=False
    )
    lookup = lookup.set_index("postcode_join", verify_integrity=True)
    audit = {
        "archive_members_read": len(members),
        "raw_lookup_rows": sum(len(frame) for frame in frames),
        "blank_lookup_postcodes": blank_postcodes,
        "duplicate_lookup_postcodes": duplicate_postcodes,
        "unique_lookup_postcodes": len(lookup),
        "greater_london_postcodes": int(lookup["is_greater_london"].sum()),
    }
    return lookup, audit


def create_validation_map(frame: pd.DataFrame, output_path: Path) -> None:
    """Create a deterministic coordinate sanity-check map from a bounded sample."""
    sample_size = min(len(frame), 50_000)
    sample = frame.sample(sample_size, random_state=42) if sample_size else frame
    figure, axis = plt.subplots(figsize=(7.5, 8.5))
    axis.scatter(
        sample["easting"],
        sample["northing"],
        s=1,
        alpha=0.16,
        linewidths=0,
        color="#2C6E9B",
    )
    axis.set_title("Greater London transaction locations\nONS postcode centroids")
    axis.set_xlabel("British National Grid easting (m)")
    axis.set_ylabel("British National Grid northing (m)")
    axis.set_aspect("equal", adjustable="box")
    axis.grid(alpha=0.15)
    figure.tight_layout()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(output_path, dpi=180)
    plt.close(figure)


def build_geography(
    transactions_path: Path,
    postcode_archive: Path,
    output_path: Path,
    audit_path: Path,
    map_path: Path,
    unmatched_path: Path,
) -> dict[str, Any]:
    """Join postcode geography in row groups and write Greater London records."""
    lookup, lookup_audit = load_postcode_lookup(postcode_archive)
    parquet = pq.ParquetFile(transactions_path)
    temporary = output_path.with_suffix(output_path.suffix + ".part")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    if temporary.exists():
        temporary.unlink()

    writer: pq.ParquetWriter | None = None
    totals = {
        "input_transactions": 0,
        "matched_postcode": 0,
        "unmatched_postcode": 0,
        "matched_outside_greater_london": 0,
        "greater_london_transactions": 0,
        "missing_coordinates_after_match": 0,
        "london_missing_coordinates": 0,
        "london_invalid_bng_coordinates": 0,
    }
    years: dict[str, int] = {}
    map_samples: list[pd.DataFrame] = []
    unmatched_postcodes: Counter[str] = Counter()

    try:
        for row_group in range(parquet.metadata.num_row_groups):
            batch_number = row_group + 1
            table = parquet.read_row_group(row_group)
            frame = table.to_pandas()
            totals["input_transactions"] += len(frame)
            joined = frame.join(lookup, on="postcode_join", how="left")
            matched = joined["local_authority_code"].notna()
            london = joined["is_greater_london"].fillna(False).astype(bool)
            coordinates_present = joined["easting"].notna() & joined["northing"].notna()
            valid_bng = joined["easting"].between(490_000, 570_000) & joined[
                "northing"
            ].between(150_000, 210_000)

            totals["matched_postcode"] += int(matched.sum())
            totals["unmatched_postcode"] += int((~matched).sum())
            unmatched_postcodes.update(
                joined.loc[~matched, "postcode_join"].dropna().astype(str)
            )
            totals["matched_outside_greater_london"] += int((matched & ~london).sum())
            totals["greater_london_transactions"] += int(london.sum())
            totals["missing_coordinates_after_match"] += int(
                (matched & ~coordinates_present).sum()
            )
            totals["london_missing_coordinates"] += int(
                (london & ~coordinates_present).sum()
            )
            totals["london_invalid_bng_coordinates"] += int(
                (london & coordinates_present & ~valid_bng).sum()
            )

            london_frame = joined.loc[london & coordinates_present & valid_bng].copy()
            london_frame = london_frame.drop(columns=["is_greater_london"])
            if london_frame.empty:
                continue
            for year, count in london_frame["transaction_year"].value_counts().items():
                years[str(int(year))] = years.get(str(int(year)), 0) + int(count)
            if len(map_samples) < 10:
                map_samples.append(london_frame[["easting", "northing"]].head(5_000))

            output_table = pa.Table.from_pandas(london_frame, preserve_index=False)
            if writer is None:
                writer = pq.ParquetWriter(
                    temporary,
                    output_table.schema,
                    compression="zstd",
                    use_dictionary=True,
                )
            writer.write_table(output_table)
            print(
                f"Processed row group {batch_number}/{parquet.metadata.num_row_groups}",
                flush=True,
            )
    finally:
        if writer is not None:
            writer.close()

    if writer is None or not temporary.exists():
        raise ValueError("No valid Greater London transactions were produced")
    temporary.replace(output_path)
    map_frame = pd.concat(map_samples, ignore_index=True)
    create_validation_map(map_frame, map_path)
    unmatched_path.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(
        sorted(unmatched_postcodes.items(), key=lambda item: (-item[1], item[0])),
        columns=["postcode_join", "transaction_count"],
    ).to_csv(unmatched_path, index=False)

    retained_rows = pq.ParquetFile(output_path).metadata.num_rows
    if retained_rows != totals["greater_london_transactions"]:
        removed = totals["london_missing_coordinates"] + totals[
            "london_invalid_bng_coordinates"
        ]
        if retained_rows != totals["greater_london_transactions"] - removed:
            raise AssertionError("London output row reconciliation failed")

    audit = {
        "schema_version": "1.0.0",
        "generated_utc": datetime.now(UTC).replace(microsecond=0).isoformat(),
        "inputs": {
            "transactions": transactions_path.as_posix(),
            "postcode_archive": postcode_archive.as_posix(),
        },
        "output": output_path.as_posix(),
        "output_bytes": output_path.stat().st_size,
        "validation_map": map_path.as_posix(),
        "unmatched_postcodes": unmatched_path.as_posix(),
        "london_rule": "ONSPD local-authority code starts with E09",
        "coordinate_crs": "EPSG:27700",
        "lookup": lookup_audit,
        "totals": totals,
        "output_rows": retained_rows,
        "output_rows_by_year": dict(sorted(years.items())),
    }
    audit_path.parent.mkdir(parents=True, exist_ok=True)
    audit_path.write_text(json.dumps(audit, indent=2) + "\n", encoding="utf-8")
    return audit
