# Descriptive Analysis

## Purpose

Phase 7 documents the London transaction sample before econometric modelling.
Every table and figure is generated directly from the Phase 6 base dataset.

## Execution

```bash
source .venv/bin/activate
make descriptive
```

## Headline sample statistics

| Measure | Result |
|---|---:|
| Transactions | 448,455 |
| Period | 1 January 2021–31 December 2025 |
| Median nominal price | £515,000 |
| Median real 2024 price | £549,671.59 |
| Median station distance | 592.88 m |
| Share within 800 m of a station | 68.42% |
| London local authorities | 33 |
| 2021 LSOAs | 4,993 |

## Descriptive patterns

- Nominal annual median prices increase from £500,000 in 2021 to £522,000 in
  2025, while the CPI-adjusted annual median declines from approximately
  £604,242 to £505,737 in 2024-price terms.
- Flats and maisonettes represent 242,706 transactions and have a median price
  of £440,500. Detached homes have a median of £841,750.
- Property mix changes substantially with station distance. Flats constitute
  77.9% of transactions within 250 metres but 19.5% beyond 2,000 metres.
- The unadjusted median price is £525,000 within 250 metres and £440,000 beyond
  2,000 metres. This raw difference combines location, property mix, new-build
  share and other factors; it is not an estimate of a transport premium.
- Spatial plots show strong geographic price variation, supporting the planned
  use of fine local-area controls.

## Outputs

Six CSV tables are written to `outputs/tables/descriptive/`:

- sample overview;
- yearly market summary;
- monthly market summary;
- property-type summary;
- station-distance summary; and
- local-authority summary.

Five PNG figures are written to `outputs/figures/descriptive/`:

- monthly nominal and real median prices;
- nominal price distribution;
- median price by property type;
- transactions and unadjusted prices by station-distance band; and
- spatial price pattern.

The machine-readable output register is
`outputs/tables/descriptive_analysis_audit.json`.

## Interpretation rule

All Phase 7 findings are descriptive. Differences between distance groups must
not be described as causal or as adjusted transport effects. The subsequent
hedonic models must account for observed property type, tenure, new-build
status, transaction timing and local geography. Floor area and construction
age remain unavailable until the authenticated EPC extension is completed.
