# Rail-Based Public Transport Accessibility Features

## Purpose

Phase 5 converts the London NaPTAN access-node extract into a station-complex
layer and measures transaction-level proximity to rail-based public transport.

## Execution

```bash
source .venv/bin/activate
make build-transport
```

## Station-layer construction

The pipeline:

1. Retains active NaPTAN rail-station entrances (`RSE`) and metro/Underground/
   DLR access points (`TMU`).
2. Excludes inactive points and Croydon Tramlink access points identified by
   the official London tram ATCO prefix.
3. Requires complete British National Grid and latitude/longitude coordinates.
4. Normalizes station names by removing mode and station suffixes.
5. Groups entrances sharing a normalized station identity.
6. Uses median entrance coordinates as the station-complex location.
7. Preserves whether each complex contains rail, metro/DLR or both modes.

This avoids treating multiple entrances to the same station as separate nearby
stations. Large interchanges can still have a representative point displaced
from a particular entrance; the limitation should be disclosed when interpreting
very small distance differences.

## Transaction features

For every London transaction, the pipeline calculates:

- nearest station ID, name and mode membership;
- straight-line distance to the nearest station in metres;
- log of one plus nearest-station distance;
- indicators within 250, 400, 500, 800, 1,000 and 2,000 metres;
- station-complex counts within 500 and 1,000 metres; and
- preregistered distance bands: 0–250, 250–500, 500–800, 800–1,200,
  1,200–2,000 and more than 2,000 metres.

Distances use British National Grid coordinates (`EPSG:27700`) and are
Euclidean rather than walking-network distances.

## Results

| Measure | Result |
|---|---:|
| Raw NaPTAN access points | 21,295 |
| Rail/metro access points | 1,192 |
| Inactive excluded | 1 |
| Tram access points excluded | 45 |
| Selected access points | 1,146 |
| Station complexes | 574 |
| Rail-only complexes | 311 |
| Metro/DLR-only complexes | 234 |
| Combined interchanges | 29 |
| Transactions enriched | 448,455 |
| Median nearest-station distance | 592.88 m |
| Transactions within 500 m | 39.85% |
| Transactions within 800 m | 68.42% |
| Transactions within 1,000 m | 80.34% |

## Outputs

- `data/processed/london_transactions_transport.parquet`
- `data/processed/london_rail_station_complexes.parquet`
- `data/processed/transport_feature_audit.json`

## Limitations

- The NaPTAN snapshot represents current published access points rather than a
  complete transaction-date-specific network for 2021–2025.
- Station opening and closure dates have not yet been reconstructed.
- Straight-line distance does not represent walking distance, travel time,
  service frequency, reliability, fare zones or destination accessibility.
- Name-based interchange consolidation is transparent and reproducible but can
  differ from an operator's formal station-complex definition.
