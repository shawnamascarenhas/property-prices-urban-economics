"""Download and validate HM Land Registry annual Price Paid Data files."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import ssl
import sys
import time
import urllib.error
import urllib.request
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any

import certifi

SOURCE_PAGE = (
    "https://www.gov.uk/government/statistical-data-sets/"
    "price-paid-data-yearly-file"
)
BASE_URL = "https://price-paid-data.publicdata.landregistry.gov.uk"
DEFAULT_YEARS = tuple(range(2021, 2026))
EXPECTED_COLUMNS = 16
CHUNK_SIZE = 4 * 1024 * 1024
PROGRESS_INTERVAL = 64 * 1024 * 1024


def sha256_file(path: Path) -> str:
    """Return the SHA-256 checksum for a file."""
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(CHUNK_SIZE), b""):
            digest.update(chunk)
    return digest.hexdigest()


def download_file(
    url: str,
    destination: Path,
    prior_record: dict[str, Any] | None = None,
    retries: int = 4,
) -> dict[str, Any]:
    """Download a file atomically and return acquisition metadata."""
    destination.parent.mkdir(parents=True, exist_ok=True)
    partial = destination.with_suffix(destination.suffix + ".part")

    if destination.exists():
        print(f"Using existing raw file: {destination}", flush=True)
        checksum = sha256_file(destination)
        if prior_record and prior_record.get("sha256") != checksum:
            raise ValueError(
                f"Existing raw file checksum differs from its acquisition record: "
                f"{destination}"
            )
        return {
            "downloaded_utc": (
                prior_record.get("downloaded_utc") if prior_record else None
            ),
            "bytes": destination.stat().st_size,
            "sha256": checksum,
            "downloaded_now": False,
        }

    for attempt in range(1, retries + 1):
        try:
            if partial.exists():
                partial.unlink()
            request = urllib.request.Request(
                url,
                headers={"User-Agent": "urban-property-research/0.1"},
            )
            tls_context = ssl.create_default_context(cafile=certifi.where())
            started = time.monotonic()
            written = 0
            next_progress = PROGRESS_INTERVAL
            digest = hashlib.sha256()
            print(f"Downloading {url}", flush=True)
            with urllib.request.urlopen(
                request,
                timeout=120,
                context=tls_context,
            ) as response:
                status = getattr(response, "status", 200)
                if status != 200:
                    raise RuntimeError(f"Unexpected HTTP status {status}")
                with partial.open("wb") as output:
                    while True:
                        chunk = response.read(CHUNK_SIZE)
                        if not chunk:
                            break
                        output.write(chunk)
                        digest.update(chunk)
                        written += len(chunk)
                        if written >= next_progress:
                            elapsed = max(time.monotonic() - started, 0.001)
                            rate = written / elapsed / (1024 * 1024)
                            print(
                                f"  {written / (1024 * 1024):.0f} MiB "
                                f"({rate:.1f} MiB/s)",
                                flush=True,
                            )
                            next_progress += PROGRESS_INTERVAL
            if written == 0:
                raise RuntimeError("Downloaded file is empty")
            os.replace(partial, destination)
            timestamp = datetime.now(UTC).replace(microsecond=0).isoformat()
            print(
                f"Saved {destination.name}: {written:,} bytes; "
                f"SHA-256 {digest.hexdigest()}",
                flush=True,
            )
            return {
                "downloaded_utc": timestamp,
                "bytes": written,
                "sha256": digest.hexdigest(),
                "downloaded_now": True,
            }
        except (OSError, RuntimeError, urllib.error.URLError) as error:
            if partial.exists():
                partial.unlink()
            if attempt == retries:
                raise
            delay = 2**attempt
            print(
                f"Attempt {attempt} failed for {url}: {error}; retrying in {delay}s",
                file=sys.stderr,
                flush=True,
            )
            time.sleep(delay)

    raise AssertionError("Unreachable")


def validate_csv(path: Path, expected_year: int) -> dict[str, Any]:
    """Stream-validate a headerless annual Price Paid Data CSV."""
    rows = 0
    category_counts: dict[str, int] = {}
    property_type_counts: dict[str, int] = {}
    min_date: str | None = None
    max_date: str | None = None
    invalid_column_rows = 0
    invalid_price_rows = 0
    invalid_date_rows = 0

    with path.open("r", encoding="utf-8-sig", newline="") as stream:
        reader = csv.reader(stream)
        for row_number, row in enumerate(reader, start=1):
            rows += 1
            if len(row) != EXPECTED_COLUMNS:
                invalid_column_rows += 1
                if invalid_column_rows <= 5:
                    print(
                        f"Invalid column count in {path.name} row {row_number}: "
                        f"{len(row)}",
                        file=sys.stderr,
                    )
                continue
            try:
                price = int(row[1])
                if price <= 0:
                    invalid_price_rows += 1
            except ValueError:
                invalid_price_rows += 1
            date_text = row[2][:10]
            try:
                parsed_date = date.fromisoformat(date_text)
                if parsed_date.year != expected_year:
                    invalid_date_rows += 1
                min_date = date_text if min_date is None else min(min_date, date_text)
                max_date = date_text if max_date is None else max(max_date, date_text)
            except ValueError:
                invalid_date_rows += 1
            property_type_counts[row[4]] = property_type_counts.get(row[4], 0) + 1
            category_counts[row[14]] = category_counts.get(row[14], 0) + 1

    if rows == 0:
        raise ValueError(f"{path} contains no rows")
    if invalid_column_rows or invalid_price_rows or invalid_date_rows:
        raise ValueError(
            f"Validation failed for {path.name}: rows={rows:,}, "
            f"invalid_columns={invalid_column_rows:,}, "
            f"invalid_prices={invalid_price_rows:,}, "
            f"invalid_dates={invalid_date_rows:,}"
        )
    unexpected_property_types = set(property_type_counts) - {"D", "S", "T", "F", "O"}
    unexpected_categories = set(category_counts) - {"A", "B"}
    if unexpected_property_types or unexpected_categories:
        raise ValueError(
            f"Unexpected codes in {path.name}: property_types="
            f"{sorted(unexpected_property_types)}, categories="
            f"{sorted(unexpected_categories)}"
        )

    print(
        f"Validated {path.name}: {rows:,} rows, {min_date} to {max_date}",
        flush=True,
    )
    return {
        "rows": rows,
        "columns": EXPECTED_COLUMNS,
        "min_transaction_date": min_date,
        "max_transaction_date": max_date,
        "category_counts": category_counts,
        "property_type_counts": property_type_counts,
        "validation_status": "passed",
    }


def acquire(years: tuple[int, ...], output_dir: Path) -> dict[str, Any]:
    """Acquire all requested years and write a machine-readable audit record."""
    audit_path = output_dir / "acquisition_manifest.json"
    prior_by_year: dict[int, dict[str, Any]] = {}
    if audit_path.exists():
        prior_audit = json.loads(audit_path.read_text(encoding="utf-8"))
        prior_by_year = {
            int(record["year"]): record for record in prior_audit.get("files", [])
        }

    records: list[dict[str, Any]] = []
    for year in years:
        url = f"{BASE_URL}/pp-{year}.csv"
        destination = output_dir / f"pp-{year}.csv"
        acquisition = download_file(url, destination, prior_by_year.get(year))
        validation = validate_csv(destination, year)
        records.append(
            {
                "source_id": "HMLR-PPD",
                "year": year,
                "source_url": url,
                "source_page": SOURCE_PAGE,
                "local_path": destination.as_posix(),
                **acquisition,
                **validation,
            }
        )

    audit = {
        "schema_version": "1.0.0",
        "generated_utc": datetime.now(UTC)
        .replace(microsecond=0)
        .isoformat(),
        "checksum_algorithm": "SHA-256",
        "files": records,
        "total_bytes": sum(record["bytes"] for record in records),
        "total_rows": sum(record["rows"] for record in records),
    }
    audit_path.write_text(json.dumps(audit, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote acquisition audit: {audit_path}", flush=True)
    return audit


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--years",
        nargs="+",
        type=int,
        default=DEFAULT_YEARS,
        help="Annual files to acquire (default: 2021 2022 2023 2024 2025)",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("data/raw/hmlr"),
        help="Raw output directory",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    invalid_years = [year for year in args.years if year < 1995]
    if invalid_years:
        raise SystemExit(f"Invalid Price Paid Data years: {invalid_years}")
    audit = acquire(tuple(sorted(set(args.years))), args.output_dir)
    print(
        f"Acquisition complete: {len(audit['files'])} files, "
        f"{audit['total_rows']:,} rows, {audit['total_bytes']:,} bytes",
        flush=True,
    )


if __name__ == "__main__":
    main()

