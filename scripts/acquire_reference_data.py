"""Acquire and validate official geography, transport, and inflation sources."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import re
import ssl
import urllib.request
import zipfile
from datetime import UTC, datetime
from pathlib import Path, PurePosixPath
from typing import Any

import certifi

CHUNK_SIZE = 4 * 1024 * 1024
USER_AGENT = "urban-property-research/0.1"

SOURCES = {
    "onspd": {
        "source_id": "ONSPD",
        "url": (
            "https://www.arcgis.com/sharing/rest/content/items/"
            "9e5a92a3cfb14dc7ad43d6ea7a7b8c7f/data"
        ),
        "source_page": "https://geoportal.statistics.gov.uk/",
        "destination": Path("data/raw/ons_postcodes/ONSPD_AUG_2026.zip"),
        "edition": "August 2026",
        "licence": "ONS Geography product-specific terms",
    },
    "naptan": {
        "source_id": "NAPTAN",
        "url": (
            "https://naptan.api.dft.gov.uk/v1/access-nodes"
            "?dataFormat=csv&atcoAreaCodes=490"
        ),
        "source_page": "https://beta-naptan.dft.gov.uk/download",
        "destination": Path("data/raw/transport/naptan/naptan-london-490.csv"),
        "edition": "live API snapshot",
        "licence": "Open Government Licence v3.0",
    },
    "cpi": {
        "source_id": "ONS-CPI-D7BT",
        "url": (
            "https://www.ons.gov.uk/generator?format=csv&uri=/economy/"
            "inflationandpriceindices/timeseries/d7bt/mm23"
        ),
        "source_page": (
            "https://www.ons.gov.uk/economy/inflationandpriceindices/"
            "timeseries/d7bt/mm23"
        ),
        "destination": Path("data/raw/inflation/ons-cpi-d7bt.csv"),
        "edition": "latest available at acquisition",
        "licence": "Open Government Licence v3.0",
    },
}


def sha256_file(path: Path) -> str:
    """Return the SHA-256 checksum for a file."""
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(CHUNK_SIZE), b""):
            digest.update(chunk)
    return digest.hexdigest()


def download_file(url: str, destination: Path) -> dict[str, Any]:
    """Download a source atomically, preserving any existing raw file."""
    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.exists():
        return {
            "downloaded_utc": datetime.fromtimestamp(
                destination.stat().st_mtime, tz=UTC
            )
            .replace(microsecond=0)
            .isoformat(),
            "downloaded_now": False,
            "bytes": destination.stat().st_size,
            "sha256": sha256_file(destination),
        }

    partial = destination.with_suffix(destination.suffix + ".part")
    if partial.exists():
        partial.unlink()
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    context = ssl.create_default_context(cafile=certifi.where())
    digest = hashlib.sha256()
    written = 0
    try:
        with (
            urllib.request.urlopen(request, timeout=180, context=context) as response,
            partial.open("wb") as output,
        ):
            while chunk := response.read(CHUNK_SIZE):
                output.write(chunk)
                digest.update(chunk)
                written += len(chunk)
        if written == 0:
            raise ValueError(f"Official source returned an empty file: {url}")
        os.replace(partial, destination)
    except Exception:
        if partial.exists():
            partial.unlink()
        raise

    return {
        "downloaded_utc": datetime.now(UTC).replace(microsecond=0).isoformat(),
        "downloaded_now": True,
        "bytes": written,
        "sha256": digest.hexdigest(),
    }


def validate_zip_paths(archive: zipfile.ZipFile) -> None:
    """Reject unsafe archive member paths."""
    for name in archive.namelist():
        member = PurePosixPath(name)
        if member.is_absolute() or ".." in member.parts:
            raise ValueError(f"Unsafe archive path: {name}")


def validate_onspd(path: Path) -> dict[str, Any]:
    """Validate the ONSPD archive and locate its postcode CSV partitions."""
    required_groups = {
        "postcode": {"pcds"},
        "easting": {"east1m", "oseast1m"},
        "northing": {"north1m", "osnrth1m"},
        "latitude": {"lat"},
        "longitude": {"long"},
        "lsoa_2021": {"lsoa21cd", "lsoa21"},
        "local_authority": {"lad26cd", "ladcd"},
    }
    with zipfile.ZipFile(path) as archive:
        validate_zip_paths(archive)
        csv_members = [name for name in archive.namelist() if name.lower().endswith(".csv")]
        if not csv_members:
            raise ValueError("ONSPD archive contains no CSV files")
        candidate = next(
            (name for name in csv_members if "multi_csv" in name.lower()),
            csv_members[0],
        )
        with archive.open(candidate) as stream:
            header = stream.readline().decode("utf-8-sig").strip()
        columns = {value.strip().lower() for value in next(csv.reader([header]))}
        missing = [
            group
            for group, alternatives in required_groups.items()
            if columns.isdisjoint(alternatives)
        ]
        if missing:
            raise ValueError(f"ONSPD required column groups missing: {sorted(missing)}")
    return {
        "container": "zip",
        "csv_members": len(csv_members),
        "sample_member": candidate,
        "sample_columns": sorted(columns),
        "required_column_groups_present": sorted(required_groups),
        "validation_status": "passed",
    }


def validate_naptan(path: Path) -> dict[str, Any]:
    """Validate and profile the London NaPTAN CSV."""
    required = {"ATCOCode", "CommonName", "Longitude", "Latitude", "StopType", "Status"}
    stop_types: dict[str, int] = {}
    statuses: dict[str, int] = {}
    rows = 0
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        columns = set(reader.fieldnames or [])
        missing = required - columns
        if missing:
            raise ValueError(f"NaPTAN required columns missing: {sorted(missing)}")
        for row in reader:
            rows += 1
            stop_type = row["StopType"] or "<missing>"
            status = row["Status"] or "<missing>"
            stop_types[stop_type] = stop_types.get(stop_type, 0) + 1
            statuses[status] = statuses.get(status, 0) + 1
    if rows == 0 or not ({"TMU", "RSE"} & set(stop_types)):
        raise ValueError("NaPTAN extract has no usable rail or metro access points")
    return {
        "container": "csv",
        "rows": rows,
        "stop_type_counts": stop_types,
        "status_counts": statuses,
        "validation_status": "passed",
    }


def validate_cpi(path: Path) -> dict[str, Any]:
    """Validate the ONS D7BT series and its monthly study-period observations."""
    metadata: dict[str, str] = {}
    monthly: dict[str, float] = {}
    with path.open(encoding="utf-8-sig", newline="") as stream:
        for row in csv.reader(stream):
            if len(row) < 2:
                continue
            period, value = row[0].strip(), row[1].strip()
            if period in {"Title", "CDID", "Source dataset ID", "Unit", "Release date"}:
                metadata[period] = value
            if re.fullmatch(r"\d{4} [A-Z]{3,4}", period):
                try:
                    monthly[period] = float(value)
                except ValueError:
                    continue
    if metadata.get("CDID") != "D7BT":
        raise ValueError("Unexpected ONS CPI series; expected D7BT")
    study_values = {
        period: value
        for period, value in monthly.items()
        if 2021 <= int(period[:4]) <= 2025
    }
    if len(study_values) != 60:
        raise ValueError(f"Expected 60 monthly CPI values for 2021-2025; found {len(study_values)}")
    return {
        "container": "csv",
        "series_id": metadata["CDID"],
        "title": metadata.get("Title"),
        "unit": metadata.get("Unit"),
        "release_date": metadata.get("Release date"),
        "study_period_months": len(study_values),
        "validation_status": "passed",
    }


VALIDATORS = {"onspd": validate_onspd, "naptan": validate_naptan, "cpi": validate_cpi}


def acquire(selected: list[str], manifest_path: Path) -> dict[str, Any]:
    """Acquire selected sources and write a machine-readable audit manifest."""
    existing: dict[str, dict[str, Any]] = {}
    if manifest_path.exists():
        prior = json.loads(manifest_path.read_text(encoding="utf-8"))
        existing = {record["key"]: record for record in prior.get("files", [])}

    records = dict(existing)
    for key in selected:
        source = SOURCES[key]
        destination = source["destination"]
        print(f"Acquiring {source['source_id']} -> {destination}", flush=True)
        acquisition = download_file(source["url"], destination)
        validation = VALIDATORS[key](destination)
        downloaded_utc = acquisition["downloaded_utc"]
        if downloaded_utc is None and key in records:
            downloaded_utc = records[key].get("downloaded_utc")
        records[key] = {
            "key": key,
            **{name: value for name, value in source.items() if name != "destination"},
            "local_path": destination.as_posix(),
            **acquisition,
            "downloaded_utc": downloaded_utc,
            **validation,
        }
        print(f"Validated {source['source_id']}: {acquisition['bytes']:,} bytes", flush=True)

    audit = {
        "schema_version": "1.0.0",
        "generated_utc": datetime.now(UTC).replace(microsecond=0).isoformat(),
        "checksum_algorithm": "SHA-256",
        "files": [records[key] for key in sorted(records)],
    }
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(json.dumps(audit, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote acquisition manifest: {manifest_path}", flush=True)
    return audit


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "sources",
        nargs="*",
        default=None,
        help="Sources to acquire (default: all)",
    )
    parser.add_argument(
        "--manifest",
        type=Path,
        default=Path("data/raw/reference_acquisition_manifest.json"),
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    selected = args.sources or sorted(SOURCES)
    invalid = sorted(set(selected) - set(SOURCES))
    if invalid:
        raise SystemExit(f"Unknown sources {invalid}; choose from {sorted(SOURCES)}")
    acquire(selected, args.manifest)


if __name__ == "__main__":
    main()
