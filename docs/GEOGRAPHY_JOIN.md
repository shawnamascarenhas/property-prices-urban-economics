# Official Postcode Geography and Greater London Sample

## Purpose

Phase 4 matches the cleaned HMLR transactions to the August 2026 ONS Postcode
Directory and constructs the Greater London analytical geography.

## Execution

```bash
source .venv/bin/activate
make build-geography
```

## Method

1. Read the 124 postcode-area CSV partitions from the original ONSPD archive.
2. Retain postcode, postcode lifecycle dates, British National Grid coordinates,
   latitude/longitude, 2021 LSOA, local-authority and region codes.
3. Normalize postcodes to uppercase values without whitespace.
4. Validate uniqueness before joining.
5. Left-join the geography to the Phase 3 transaction file by normalized
   postcode.
6. Define Greater London using official local-authority codes beginning `E09`.
7. Require nonmissing coordinates within the documented London British National
   Grid validation envelope.
8. Write the retained transactions to compressed Parquet.
9. Record unmatched postcodes and generate a deterministic location map.

The London boundary decision uses official administrative codes, not free-text
town, district or county fields from Land Registry.

## Results

| Measure | Result |
|---|---:|
| Input cleaned transactions | 4,251,107 |
| Official-postcode matches | 4,251,068 |
| Unmatched transactions | 39 |
| Match rate | 99.9991% |
| Matched outside Greater London | 3,802,613 |
| Greater London transactions | 448,455 |
| London rows missing coordinates | 0 |
| London rows with invalid coordinates | 0 |
| London local authorities represented | 33 |
| 2021 LSOAs represented | 4,993 |

## Outputs

- `data/interim/london_transactions_geocoded.parquet`
- `data/interim/geography_join_audit.json`
- `data/interim/unmatched_transaction_postcodes.csv`
- `outputs/maps/london_transaction_location_validation.png`

## Limitation

The ONSPD is an August 2026 snapshot applied to transactions from 2021–2025.
Coordinates are postcode centroids rather than individual-building locations.
Terminated postcodes remain in ONSPD, which improves historical matching, but
the assigned statistical geography reflects the lookup edition rather than a
transaction-date-specific boundary vintage.
