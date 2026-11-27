# Property Prices & Urban Economics Research Platform

This project studies how proximity to rail-based public transport is associated
with residential sale prices in Greater London from 2021 through 2025.

## Research question

How is proximity to rail-based public transport associated with residential
sale prices after controlling for observable property characteristics,
neighbourhood, and transaction date?

The primary exposure is whether a property is within 800 metres of an
operational rail-based station. Results will be interpreted as conditional
associations, not causal effects.

## Project status

- Step 1 — research specification: complete
- Step 2 — repository scaffold: complete
- Step 3 — Python environment and pinned dependencies: complete
- Step 4 — data-source manifest: complete
- Step 5 — HM Land Registry transaction-data acquisition: complete
- Step 6 — EPC acquisition workflow: ready; authenticated download required
- Phase 2 public reference-data acquisition: complete
  - ONS Postcode Directory, August 2026: acquired and validated
  - London NaPTAN access nodes: acquired and validated
  - ONS CPI series D7BT: acquired and validated
- Authenticated EPC download and remaining analysis: pending
- Phase 3 HMLR transaction cleaning: complete
  - 5,145,851 raw rows audited
  - 4,251,107 standardized rows written to compressed Parquet
  - Cleaning methodology and year-level exclusions documented
- Phase 4 official postcode geography: complete
  - 99.9991% transaction-postcode match rate
  - 448,455 valid transactions across all 33 Greater London authorities
  - Coordinate validation map and unmatched-postcode audit generated
- Phase 5 transport accessibility features: complete
  - 1,146 active rail/metro access points consolidated into 574 complexes
  - All 448,455 London transactions assigned proximity and density measures
  - Median nearest-station distance: 592.88 metres
- Phase 6 base econometric dataset: complete
  - 448,455 rows eligible for the base model sample
  - Monthly CPI adjustment and constant-2024 price outcomes added
  - EPC-enhanced comparison samples remain pending authenticated data
- Phase 7 descriptive analysis: complete
  - Six reconciled descriptive tables generated
  - Five visually verified analytical figures generated
  - Unadjusted station-distance patterns explicitly labelled non-causal
- Phase 8 sequential hedonic models: complete
  - Four specifications estimated with LSOA-clustered standard errors
  - Preferred month-and-LSOA fixed-effect association: 0.53%
  - Preferred 95% confidence interval: −0.35% to 1.41%; p=0.237
- Phase 9 robustness analysis: complete
  - Fourteen alternative outcomes, exposure definitions, samples and fixed effects tested
  - Core 800 m estimates remain approximately 0.47%–0.79% across key LSOA-FE checks
  - Borough rather than LSOA effects yield 8.46%, demonstrating sensitivity to geographic control
- Phase 10 preferred-model diagnostics: complete
  - Base-model variables have no missing values; EPC coverage remains unavailable
  - Maximum core-design VIF: 8.75; station-proximity VIF: 1.00
  - Heteroskedasticity and functional-form tests reject their null hypotheses
  - Transaction-residual Moran's I: 0.0766 (permutation p=0.002)
- Phase 11 research report: complete
  - Twelve-page portfolio report synthesising data, methods, results and limitations
  - A4 PDF rendered and visually verified page by page
  - Reproducible with `make report`
- Phase 12 interactive research platform: complete
  - Six-section Streamlit experience driven by validated analytical outputs
  - Seven interactive Plotly charts, diagnostics, model tables and downloads
  - Automated component test and live-server health check passed
- Phase 13 portfolio release readiness: complete
  - Validated analytical outputs retained for reviewer access
  - Citation metadata, changelog and release checklist added
  - Checksummed release manifest and one-command release validation added

The frozen research specification is in `config/project.yaml`.
The verified source register is in `docs/DATA_SOURCES.md`.
Machine-readable acquisition evidence is stored alongside the ignored raw data
in `data/raw/hmlr/acquisition_manifest.json` and
`data/raw/reference_acquisition_manifest.json`.
The Phase 3 method and results are documented in
`docs/TRANSACTION_CLEANING.md`.
The Phase 4 method and results are documented in `docs/GEOGRAPHY_JOIN.md`.
The Phase 5 method and results are documented in `docs/TRANSPORT_FEATURES.md`.
The Phase 6 definitions and results are documented in `docs/MODEL_DATASET.md`.
The Phase 7 outputs and findings are documented in `docs/DESCRIPTIVE_ANALYSIS.md`.
The Phase 8 estimates and interpretation are documented in
`docs/MODEL_ESTIMATION.md`.
The Phase 9 checks and interpretation are documented in
`docs/ROBUSTNESS_ANALYSIS.md`.
The Phase 10 diagnostic evidence is documented in
`docs/MODEL_DIAGNOSTICS.md`.
The Phase 11 portfolio report is available at
`output/pdf/property_prices_urban_economics_report.pdf`.
The Phase 12 dashboard design and usage are documented in
`docs/INTERACTIVE_PLATFORM.md`.
The Phase 13 packaging and publication checklist is documented in
`docs/RELEASE_CHECKLIST.md`.

## Repository structure

```text
config/             Frozen project configuration
data/raw/           Original source files; never manually modified
data/interim/       Intermediate pipeline artifacts
data/processed/     Analysis-ready datasets
data/external/      Geographic and other reference datasets
docs/               Data, methodology, and reproducibility documentation
notebooks/          Numbered research notebooks
outputs/figures/    Static analytical figures
outputs/maps/       Static and interactive maps
outputs/models/     Serialized model artifacts
outputs/tables/     Descriptive and regression tables
report/             Final research report source and rendered output
src/urban_property/ Reusable Python package
tests/              Automated tests
```

## Data policy

Large or licensed source datasets are not committed to version control. Source
URLs, licences, download dates, checksums, transformations, and limitations will
be recorded in the data manifest during the data-acquisition stage.

## Reproduction

Create and install the environment with:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip setuptools wheel
python -m pip install -e '.[dev]'
make verify-environment
```

`pyproject.toml` contains the direct dependency constraints. `requirements.txt`
records the exact resolved environment used for development and validation.

Launch the interactive research platform with:

```bash
source .venv/bin/activate
make app
```

