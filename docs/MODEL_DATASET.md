# Base Econometric Dataset

## Purpose

Phase 6 converts the transport-enriched London transactions into the base
econometric dataset. It creates outcome transformations, monthly inflation
adjustment, time controls and explicit sample-eligibility flags.

## Execution

```bash
source .venv/bin/activate
make build-model-data
```

## Price outcomes

The primary outcome is the natural logarithm of nominal sale price:

```text
log_sale_price = ln(sale_price)
```

The robustness outcome expresses each sale in 2024 annual-average CPI terms:

```text
real_sale_price_2024_gbp
    = sale_price × 133.9 / transaction_month_cpi
```

The reference value 133.9 is the official 2024 annual observation in ONS CPI
series D7BT. The transaction-month index is used in the denominator, preserving
monthly rather than annual inflation variation.

## Controls and sample flags

The base dataset contains:

- property type;
- new-build status;
- tenure;
- transaction month, quarter and sequential month index;
- London local-authority and 2021 LSOA identifiers;
- rail-accessibility features from Phase 5; and
- nominal and real price outcomes.

Explicit Boolean flags identify records with core property controls, location
controls, transport features and EPC controls. `base_model_sample` requires the
first three groups and a valid log-price outcome.

## Results

| Measure | Result |
|---|---:|
| Input transactions | 448,455 |
| Base-model eligible rows | 448,455 |
| Missing CPI matches | 0 |
| ONS CPI months used | 60 |
| Nominal price range | £63,000–£2,050,000 |
| Real 2024-price range | £70,244.21–£2,518,302.75 |
| Rows with EPC controls | 0 |

## Output

- `data/processed/london_model_base.parquet`
- `data/processed/model_dataset_audit.json`

## EPC extension

The base sample is intentionally usable before EPC matching. It does not claim
to control for floor area, construction age, rooms, built form or energy
performance. Those variables require the authenticated domestic EPC bulk
archive. Once supplied, a separate matched sample and high-confidence matched
sample should be built without overwriting this base dataset.

This distinction is important: estimates from the base sample can still reflect
unobserved differences in dwelling size and quality.
