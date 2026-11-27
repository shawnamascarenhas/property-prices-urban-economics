"""Build and validate the compact portfolio-release manifest."""

from __future__ import annotations

import argparse
import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "release" / "release_manifest.json"
REQUIRED_ARTIFACTS = [
    "output/pdf/property_prices_urban_economics_report.pdf",
    "outputs/tables/descriptive/sample_overview.csv",
    "outputs/tables/models/within_800m_effects.csv",
    "outputs/tables/robustness/robustness_main_effects.csv",
    "outputs/tables/diagnostics/diagnostic_tests.csv",
    "outputs/models/model_estimation_audit.json",
    "outputs/models/robustness_audit.json",
    "outputs/models/diagnostics_audit.json",
    "outputs/figures/models/within_800m_model_sequence.png",
    "outputs/figures/models/robustness_binary_effects.png",
    "outputs/figures/diagnostics/residual_distribution.png",
    "outputs/figures/diagnostics/lsoa_residual_map.png",
]


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def build_manifest() -> dict:
    """Return a deterministic inventory except for its generation timestamp."""
    artifacts = []
    for relative in REQUIRED_ARTIFACTS:
        path = ROOT / relative
        if not path.is_file():
            raise FileNotFoundError(f"Required release artifact is missing: {relative}")
        artifacts.append(
            {
                "path": relative,
                "bytes": path.stat().st_size,
                "sha256": sha256(path),
            }
        )
    return {
        "schema_version": "1.0.0",
        "project_version": "0.1.0",
        "generated_utc": datetime.now(UTC).replace(microsecond=0).isoformat(),
        "artifacts": artifacts,
    }


def validate(manifest: dict) -> list[str]:
    """Return human-readable release errors without mutating the repository."""
    errors: list[str] = []
    config = yaml.safe_load((ROOT / "config/project.yaml").read_text(encoding="utf-8"))
    if config["project"]["version"] != manifest["project_version"]:
        errors.append("Project and release-manifest versions differ")

    listed = {item["path"]: item for item in manifest["artifacts"]}
    for relative in REQUIRED_ARTIFACTS:
        path = ROOT / relative
        if relative not in listed:
            errors.append(f"Artifact absent from manifest: {relative}")
            continue
        if not path.is_file():
            errors.append(f"Artifact absent from filesystem: {relative}")
            continue
        item = listed[relative]
        if path.stat().st_size != item["bytes"]:
            errors.append(f"Size mismatch: {relative}")
        if sha256(path) != item["sha256"]:
            errors.append(f"Checksum mismatch: {relative}")

    report = ROOT / REQUIRED_ARTIFACTS[0]
    if report.is_file():
        if report.read_bytes()[:5] != b"%PDF-":
            errors.append("Research report does not have a PDF signature")
        if report.stat().st_size < 900_000:
            errors.append("Research report is unexpectedly small")

    effects = pd.read_csv(ROOT / "outputs/tables/models/within_800m_effects.csv")
    preferred = effects.loc[effects["model_id"].eq("m4_preferred")]
    if len(preferred) != 1:
        errors.append("Preferred-model output must contain exactly one row")
    else:
        row = preferred.iloc[0]
        if not (0.52 < row["percentage_effect"] < 0.54):
            errors.append("Preferred estimate differs from the validated result")
        if not (row["percentage_effect_ci_low"] < 0 < row["percentage_effect_ci_high"]):
            errors.append("Preferred confidence interval no longer contains zero")

    citation = (ROOT / "CITATION.cff").read_text(encoding="utf-8")
    if "OWNER/REPOSITORY" in citation:
        errors.append("CITATION.cff contains a placeholder repository URL")
    if not (ROOT / "app/streamlit_app.py").is_file():
        errors.append("Streamlit entry point is missing")
    return errors


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--write-manifest",
        action="store_true",
        help="Refresh release/release_manifest.json before validation",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    if args.write_manifest:
        manifest = build_manifest()
        if MANIFEST.is_file():
            prior = json.loads(MANIFEST.read_text(encoding="utf-8"))
            if (
                prior.get("project_version") == manifest["project_version"]
                and prior.get("artifacts") == manifest["artifacts"]
            ):
                manifest["generated_utc"] = prior["generated_utc"]
        MANIFEST.parent.mkdir(parents=True, exist_ok=True)
        MANIFEST.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    elif MANIFEST.is_file():
        manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    else:
        raise FileNotFoundError("Release manifest is missing; use --write-manifest")

    errors = validate(manifest)
    if errors:
        raise SystemExit("Release validation failed:\n- " + "\n- ".join(errors))
    total_bytes = sum(item["bytes"] for item in manifest["artifacts"])
    print(
        f"Release validation passed: {len(manifest['artifacts'])} artifacts, "
        f"{total_bytes / 1_000_000:.2f} MB"
    )


if __name__ == "__main__":
    main()
