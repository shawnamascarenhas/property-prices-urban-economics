# Property Prices & Urban Economics Research Platform

[![Portfolio validation](https://github.com/shawnamascarenhas/property-prices-urban-economics/actions/workflows/ci.yml/badge.svg)](https://github.com/shawnamascarenhas/property-prices-urban-economics/actions/workflows/ci.yml)
[![Python 3.11](https://img.shields.io/badge/python-3.11-3776AB.svg)](https://www.python.org/)
[![Streamlit](https://img.shields.io/badge/interactive-Streamlit-FF4B4B.svg)](https://streamlit.io/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

A reproducible Python study of how rail-based public transport accessibility is
associated with residential property prices across Greater London. The project
combines 448,455 transactions from 2021-2025 with official postcode geography,
station locations and inflation data, then estimates hedonic models with
property, transaction-month and neighbourhood controls.

> **Research question:** How is proximity to rail-based public transport
> associated with residential sale prices after controlling for observable
> property characteristics, neighbourhood and transaction date?

All results are interpreted as **conditional associations, not causal effects**.

## Headline result

The unadjusted price difference for properties within 800 metres of a station is
**10.84%**. After controlling for property type, tenure, new-build status,
transaction month and LSOA fixed effects, the preferred estimate falls to
**0.53%** (95% CI **-0.35% to 1.41%**, p=0.237).

![Sequential model estimates](outputs/figures/models/within_800m_model_sequence.png)

The large reduction after fine geographic adjustment indicates that property
composition and neighbourhood differences explain most of the raw station
premium. Replacing LSOA effects with coarser borough effects produces an 8.46%
estimate, reinforcing the importance of small-area controls.

## What the project includes

- Audited acquisition workflows for HM Land Registry, ONS postcode, London
  NaPTAN and ONS CPI data.
- A documented cleaning and spatial-join pipeline covering 5.15 million raw
  transactions.
- Accessibility measures for 574 rail-based station complexes.
- Six descriptive tables and five analytical figures.
- Four sequential hedonic models with LSOA-clustered standard errors.
- Fourteen robustness specifications covering alternative outcomes, distance
  definitions, samples, time controls and geographic effects.
- Missingness, multicollinearity, heteroskedasticity, influence,
  functional-form and spatial-residual diagnostics.
- A six-section Streamlit research platform and a visually verified 12-page
  [research report](output/pdf/property_prices_urban_economics_report.pdf).
- Automated tests, GitHub Actions validation and checksummed release artifacts.

## Interactive research platform

The Streamlit interface presents the executive result, market evidence,
econometric sequence, robustness checks, diagnostics and downloadable research
files.

```bash
git clone https://github.com/shawnamascarenhas/property-prices-urban-economics.git
cd property-prices-urban-economics
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[dev]'
make app
```

The retained analytical outputs allow the dashboard to run without committing
licensed or address-level source data.

## Methodology

The primary outcome is log transaction price and the primary exposure is an
indicator for being within 800 metres of the nearest operational rail-based
station complex. The preferred model is:

```text
log(price) = station proximity + property controls
             + transaction-month fixed effects + LSOA fixed effects
```

Property controls cover property type, new-build status and tenure. Standard
errors are clustered by 2021 LSOA. Percentage effects are calculated as
`100 * (exp(beta) - 1)`.

LSOA fixed effects remove time-invariant differences between small areas, but
they do not address property-level unobservables, changing local conditions,
station placement or household sorting. The model therefore does not identify a
causal transport effect.

## Key robustness and diagnostic findings

| Check | Result |
|---|---:|
| Preferred within-800 m estimate | 0.53% |
| 95% confidence interval | -0.35% to 1.41% |
| Flats-only estimate | 0.79% |
| Houses-only estimate | 0.60% |
| 2021-2023 estimate | 0.50% |
| 2024-2025 estimate | 0.47% |
| Borough rather than LSOA effects | 8.46% |
| Maximum core-design VIF | 8.75 |
| Station-proximity VIF | 1.00 |
| Transaction-residual Moran's I | 0.0766 (p=0.002) |

The residual tests detect heteroskedasticity, heavy tails, functional-form
limitations and modest remaining spatial dependence. These findings support
clustered inference and conservative interpretation.

## Reproducibility

Install the project and run the final release gate:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip setuptools wheel
python -m pip install -e '.[dev]'
make release-check
```

Useful targets include:

| Command | Purpose |
|---|---|
| `make descriptive` | Rebuild descriptive tables and figures |
| `make estimate-models` | Estimate the sequential hedonic models |
| `make robustness` | Run the fourteen alternative specifications |
| `make diagnostics` | Rebuild preferred-model diagnostics |
| `make report` | Generate the portfolio PDF |
| `make app` | Launch the Streamlit platform |
| `make release-check` | Validate artifacts, lint and run all tests |

Rebuilding the full pipeline requires the official source files documented in
[DATA_SOURCES.md](docs/DATA_SOURCES.md). Large raw, interim and processed data
are deliberately excluded from Git. Validated summary outputs, figures and
machine-readable audits are retained for reviewer access.

## Repository structure

```text
app/                    Streamlit research platform
config/                 Frozen research specification
data/                   Data dictionary and ignored pipeline directories
docs/                   Source, methodology and result documentation
output/pdf/             Final portfolio research report
outputs/                Validated tables, figures, maps and model audits
release/                Checksummed release manifest
scripts/                Executable pipeline entry points
src/urban_property/     Reusable analysis package
tests/                  Automated unit and application tests
```

## Documentation

- [Data sources and licensing](docs/DATA_SOURCES.md)
- [Transaction cleaning](docs/TRANSACTION_CLEANING.md)
- [Geographic linkage](docs/GEOGRAPHY_JOIN.md)
- [Transport accessibility features](docs/TRANSPORT_FEATURES.md)
- [Econometric dataset](docs/MODEL_DATASET.md)
- [Descriptive analysis](docs/DESCRIPTIVE_ANALYSIS.md)
- [Sequential model estimates](docs/MODEL_ESTIMATION.md)
- [Robustness analysis](docs/ROBUSTNESS_ANALYSIS.md)
- [Model diagnostics](docs/MODEL_DIAGNOSTICS.md)
- [Interactive platform](docs/INTERACTIVE_PLATFORM.md)
- [Release checklist](docs/RELEASE_CHECKLIST.md)

## Limitations

- Authenticated domestic EPC data were not available, so floor area,
  construction age and energy efficiency are omitted.
- Current station geography is applied to 2021-2025 transactions.
- LSOA effects do not control for property-level quality or changing local
  conditions.
- Station placement and residential sorting are not random.
- Statistical insignificance does not prove that the true association is zero.

## Data and software licences

Project software and documentation are released under the [MIT License](LICENSE).
External datasets remain subject to their original licences and attribution
requirements; they are not redistributed in this repository.

## Citation

Citation metadata are provided in [`CITATION.cff`](CITATION.cff).
