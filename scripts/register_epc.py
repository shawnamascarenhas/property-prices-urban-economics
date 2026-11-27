"""Register and validate authenticated domestic EPC bulk-download files."""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import os
import re
import shutil
import zipfile
from datetime import UTC, datetime
from pathlib import Path, PurePosixPath
from typing import Any, BinaryIO, TextIO

CHUNK_SIZE = 4 * 1024 * 1024
CERTIFICATE_NAME_PATTERN = re.compile(r"certificates?\.csv$", re.IGNORECASE)
DATE_FIELDS = ("LODGEMENT_DATE", "INSPECTION_DATE")
REQUIRED_COLUMN_GROUPS: dict[str, set[str]] = {
    "address": {"ADDRESS", "ADDRESS1"},
    "postcode": {"POSTCODE"},
    "lodgement_date": {"LODGEMENT_DATE"},
    "floor_area": {"TOTAL_FLOOR_AREA"},
    "property_type": {"PROPERTY_TYPE"},
    "energy_rating": {"CURRENT_ENERGY_RATING"},
}
DESIRED_COLUMNS = {
    "LMK_KEY",
    "ADDRESS",
    "ADDRESS1",
    "ADDRESS2",
    "ADDRESS3",
    "POSTCODE",
    "BUILDING_REFERENCE_NUMBER",
    "UPRN",
    "TOTAL_FLOOR_AREA",
    "PROPERTY_TYPE",
    "BUILT_FORM",
    "CONSTRUCTION_AGE_BAND",
    "NUMBER_HABITABLE_ROOMS",
    "CURRENT_ENERGY_RATING",
    "LODGEMENT_DATE",
    "INSPECTION_DATE",
    "LOCAL_AUTHORITY",
}


def canonical_column(value: str) -> str:
    """Convert a provider column heading to the project's canonical form."""
    return re.sub(r"[^A-Z0-9]+", "_", value.strip().upper()).strip("_")


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(CHUNK_SIZE), b""):
            digest.update(chunk)
    return digest.hexdigest()


def validate_zip_members(archive: zipfile.ZipFile) -> None:
    """Reject absolute paths and parent traversal inside archives."""
    for name in archive.namelist():
        member = PurePosixPath(name)
        if member.is_absolute() or ".." in member.parts:
            raise ValueError(f"Unsafe path in EPC archive: {name}")


def locate_certificate_members(archive: zipfile.ZipFile) -> list[str]:
    members = [
        name
        for name in archive.namelist()
        if CERTIFICATE_NAME_PATTERN.search(PurePosixPath(name).name)
    ]
    if not members:
        csv_members = [
            name for name in archive.namelist() if name.lower().endswith(".csv")
        ]
        if len(csv_members) == 1:
            members = csv_members
    if not members:
        raise ValueError("No domestic certificate CSV found in EPC archive")
    return sorted(members)


def parse_date(value: str) -> str | None:
    text = value.strip()
    if not text:
        return None
    for fmt in ("%Y-%m-%d", "%Y-%m-%d %H:%M:%S", "%d/%m/%Y"):
        try:
            return datetime.strptime(text, fmt).replace(tzinfo=UTC).date().isoformat()
        except ValueError:
            continue
    return None


def validate_certificate_stream(stream: TextIO, label: str) -> dict[str, Any]:
    """Validate an EPC certificate CSV and return a compact profile."""
    reader = csv.DictReader(stream)
    if not reader.fieldnames:
        raise ValueError(f"Certificate CSV has no header: {label}")

    column_map = {name: canonical_column(name) for name in reader.fieldnames}
    columns = set(column_map.values())
    missing_groups = [
        group
        for group, alternatives in REQUIRED_COLUMN_GROUPS.items()
        if columns.isdisjoint(alternatives)
    ]
    if missing_groups:
        raise ValueError(
            f"Missing required EPC column groups in {label}: {missing_groups}; "
            f"available={sorted(columns)}"
        )

    canonical_to_original = {canonical: original for original, canonical in column_map.items()}
    rows = 0
    nonpositive_floor_area = 0
    invalid_postcodes = 0
    min_lodgement_date: str | None = None
    max_lodgement_date: str | None = None
    property_types: dict[str, int] = {}

    floor_field = canonical_to_original["TOTAL_FLOOR_AREA"]
    postcode_field = canonical_to_original["POSTCODE"]
    property_type_field = canonical_to_original["PROPERTY_TYPE"]
    lodgement_field = canonical_to_original["LODGEMENT_DATE"]

    for row in reader:
        rows += 1
        postcode = (row.get(postcode_field) or "").strip()
        if not postcode:
            invalid_postcodes += 1
        floor_text = (row.get(floor_field) or "").strip()
        try:
            if float(floor_text) <= 0:
                nonpositive_floor_area += 1
        except ValueError:
            nonpositive_floor_area += 1
        property_type = (row.get(property_type_field) or "").strip() or "<missing>"
        property_types[property_type] = property_types.get(property_type, 0) + 1
        lodgement_date = parse_date(row.get(lodgement_field) or "")
        if lodgement_date:
            min_lodgement_date = (
                lodgement_date
                if min_lodgement_date is None
                else min(min_lodgement_date, lodgement_date)
            )
            max_lodgement_date = (
                lodgement_date
                if max_lodgement_date is None
                else max(max_lodgement_date, lodgement_date)
            )

    if rows == 0:
        raise ValueError(f"Certificate CSV contains no data rows: {label}")

    return {
        "member": label,
        "rows": rows,
        "columns": sorted(columns),
        "desired_columns_present": sorted(columns & DESIRED_COLUMNS),
        "desired_columns_missing": sorted(DESIRED_COLUMNS - columns),
        "blank_postcodes": invalid_postcodes,
        "missing_or_nonpositive_floor_area": nonpositive_floor_area,
        "min_lodgement_date": min_lodgement_date,
        "max_lodgement_date": max_lodgement_date,
        "property_type_counts": property_types,
        "validation_status": "passed",
    }


def text_wrapper(binary_stream: BinaryIO) -> TextIO:
    return io.TextIOWrapper(binary_stream, encoding="utf-8-sig", newline="")


def validate_epc_file(path: Path) -> dict[str, Any]:
    if zipfile.is_zipfile(path):
        profiles = []
        with zipfile.ZipFile(path) as archive:
            validate_zip_members(archive)
            members = locate_certificate_members(archive)
            for member in members:
                with (
                    archive.open(member) as binary_stream,
                    text_wrapper(binary_stream) as stream,
                ):
                    profiles.append(validate_certificate_stream(stream, member))
        return {
            "container": "zip",
            "archive_members": members,
            "certificate_profiles": profiles,
        }

    if path.suffix.lower() == ".csv":
        with (
            path.open("rb") as binary_stream,
            text_wrapper(binary_stream) as stream,
        ):
            profile = validate_certificate_stream(stream, path.name)
        return {
            "container": "csv",
            "archive_members": [],
            "certificate_profiles": [profile],
        }

    raise ValueError(f"Expected a ZIP or CSV EPC bulk download: {path}")


def copy_raw_file(source: Path, destination_dir: Path) -> Path:
    destination_dir.mkdir(parents=True, exist_ok=True)
    destination = destination_dir / source.name
    if destination.exists():
        if sha256_file(source) != sha256_file(destination):
            raise FileExistsError(
                f"A different raw EPC file already uses this name: {destination}"
            )
        return destination
    temporary = destination.with_suffix(destination.suffix + ".part")
    shutil.copyfile(source, temporary)
    os.replace(temporary, destination)
    return destination


def register(inputs: list[Path], output_dir: Path) -> dict[str, Any]:
    audit_path = output_dir / "acquisition_manifest.json"
    existing: dict[str, dict[str, Any]] = {}
    if audit_path.exists():
        prior = json.loads(audit_path.read_text(encoding="utf-8"))
        existing = {record["sha256"]: record for record in prior.get("files", [])}

    records = dict(existing)
    for input_path in inputs:
        source = input_path.expanduser().resolve()
        if not source.is_file():
            raise FileNotFoundError(f"EPC input file does not exist: {source}")
        checksum = sha256_file(source)
        if checksum in records:
            print(f"Already registered: {source.name}", flush=True)
            continue
        destination = copy_raw_file(source, output_dir)
        validation = validate_epc_file(destination)
        records[checksum] = {
            "source_id": "EPC-DOM",
            "original_filename": source.name,
            "local_path": destination.as_posix(),
            "registered_utc": datetime.now(UTC)
            .replace(microsecond=0)
            .isoformat(),
            "bytes": destination.stat().st_size,
            "sha256": checksum,
            **validation,
        }
        rows = sum(
            profile["rows"] for profile in validation["certificate_profiles"]
        )
        print(
            f"Registered {destination.name}: {rows:,} certificate rows; "
            f"SHA-256 {checksum}",
            flush=True,
        )

    files = sorted(records.values(), key=lambda record: record["local_path"])
    audit = {
        "schema_version": "1.0.0",
        "generated_utc": datetime.now(UTC).replace(microsecond=0).isoformat(),
        "checksum_algorithm": "SHA-256",
        "files": files,
        "total_bytes": sum(record["bytes"] for record in files),
        "total_certificate_rows": sum(
            profile["rows"]
            for record in files
            for profile in record["certificate_profiles"]
        ),
    }
    output_dir.mkdir(parents=True, exist_ok=True)
    audit_path.write_text(json.dumps(audit, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote EPC acquisition audit: {audit_path}", flush=True)
    return audit


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "inputs",
        nargs="+",
        type=Path,
        help="Authenticated EPC domestic bulk ZIP or certificate CSV file(s)",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("data/raw/epc/archives"),
        help="Raw EPC archive directory",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    register(args.inputs, args.output_dir)


if __name__ == "__main__":
    main()

