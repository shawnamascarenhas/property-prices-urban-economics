# HMLR Transaction Cleaning

## Purpose

Phase 3 converts the five immutable HM Land Registry annual Price Paid Data
files into a typed, compressed interim dataset. Geographic matching and the
Greater London restriction are deliberately deferred to Phase 4.

## Execution

```bash
source .venv/bin/activate
make clean-transactions
```

The command runs `scripts/clean_transactions.py`, which calls the reusable
implementation in `src/urban_property/clean_transactions.py`.

## Rules

The pipeline:

1. Assigns the official 16-column HMLR schema to each headerless annual file.
2. Parses the price and transaction date.
3. Creates an uppercase, whitespace-free postcode join key.
4. Retains standard category-A transactions.
5. Retains detached, semi-detached, terraced and flat/maisonette records.
6. Requires recognised old/new and freehold/leasehold codes.
7. Requires positive price, valid date and nonblank postcode.
8. Calculates exact 0.5th and 99.5th price percentiles from the eligible
   five-year sample.
9. Removes prices outside those bounds.
10. Removes repeated transaction identifiers, retaining the first occurrence.
11. Decodes categorical values and writes typed Parquet using Zstandard
    compression.

Individual exclusion counters are diagnostic flags and can overlap. The
`base_eligible_rows` and `output_rows` fields are the sequential sample totals.

## Results

| Measure | Result |
|---|---:|
| Raw records | 5,145,851 |
| Base-eligible records | 4,291,854 |
| Lower price bound | £55,000 |
| Upper price bound | £2,050,000 |
| Below lower bound | 19,528 |
| Above upper bound | 21,219 |
| Duplicate transaction identifiers | 0 |
| Final records | 4,251,107 |
| Parquet size | 126,280,749 bytes |

## Outputs

- `data/interim/hmlr_transactions_clean.parquet`
- `data/interim/hmlr_cleaning_audit.json`

Both files are generated artifacts and are ignored by Git. The audit records
the inputs, rules, year-level counts, aggregate counts and output size.

## Important interpretation

This is not yet the London analytical sample. The cleaned file covers valid
England and Wales transactions in the source years. Phase 4 will join official
postcode geography, audit unmatched postcodes and restrict observations to
Greater London.
