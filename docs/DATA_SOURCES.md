# Data Sources and Acquisition Manifest

## Manifest control

| Field | Value |
|---|---|
| Project | Property Prices & Urban Economics Research Platform |
| Study geography | Greater London |
| Study period | 1 January 2021–31 December 2025 |
| Manifest version | 1.0.0 |
| Source verification date | 7 November 2026 |
| Acquisition status | HMLR, ONSPD, London NaPTAN and ONS CPI acquired and validated; EPC requires authenticated user download |
| Checksum algorithm | SHA-256 |
| Raw-data policy | Preserve downloaded files unchanged and never overwrite them in place |

This document is the authoritative data-acquisition register. A source is not
considered acquired until its filename, download timestamp, byte size, SHA-256
checksum, licence, and source URL are recorded below.

## Source register

| ID | Dataset | Publisher | Role | Coverage selected | Format | Licence | Access status |
|---|---|---|---|---|---|---|---|
| HMLR-PPD | Price Paid Data, yearly files | HM Land Registry | Transaction prices and attributes | 2021–2025 | Headerless CSV | Open Government Licence v3.0, with additional address-data conditions | Acquired and validated 2 November 2026 |
| EPC-DOM | Domestic Energy Performance Certificate bulk data | Ministry of Housing, Communities and Local Government | Floor area and property characteristics | Certificates available at matching date for London transactions | CSV bulk extract | EPC data-service terms; confirm at download | Registration workflow ready; authenticated download required |
| ONSPD | ONS Postcode Directory | Office for National Statistics Geography | Postcode coordinates and statistical geography codes | August 2026 | ZIP with partitioned CSVs | Product-specific ONS/Ordnance Survey/Royal Mail terms | Acquired and validated 7 November 2026 |
| GLA-LSOA | Statistical LSOA 2021 boundaries for London | Greater London Authority / ONS Geography | LSOA polygons and fixed-effect geography | December 2021 geography | ZIP containing spatial files | Open Government Licence v2 plus stated Crown/OS attribution | Public; verified |
| GLA-BND | Greater London and London borough boundaries | Greater London Authority / Ordnance Survey | Study boundary, borough assignment and maps | Latest published version used at acquisition | GeoPackage/ZIP | Open Government Licence v3.0 for borough product; verify Greater London file terms | Public; verified |
| TFL-STN | TfL station locations and Unified API data | Transport for London | Optional station identity and mode validation | Operational network relevant to 2021–2025 | KML and/or JSON | TfL open-data terms | Registration required for the documented live station feed; deferred |
| NAPTAN | National Public Transport Access Nodes | Department for Transport | Primary rail and metro access-point source | London ATCO area 490 snapshot | CSV | Open Government Licence v3.0 | Acquired and validated 7 November 2026 |
| ONS-CPI-D7BT | CPI all-items index, 2015=100 | Office for National Statistics | Convert nominal sale prices to constant-price robustness outcomes | Monthly values covering 2021–2025 | CSV | Open Government Licence v3.0 | Acquired and validated 7 November 2026 |
| IMD19 | English Indices of Deprivation 2019 | Ministry of Housing, Communities and Local Government | Optional neighbourhood deprivation control | 2019 LSOA index | CSV/XLSX | Open Government Licence v3.0 | Public; optional |

## 1. HM Land Registry Price Paid Data (`HMLR-PPD`)

### Official sources

- [Yearly Price Paid Data files](https://www.gov.uk/government/statistical-data-sets/price-paid-data-yearly-file)
- [Price Paid Data access and field guidance](https://www.gov.uk/guidance/about-the-price-paid-data)
- [HM Land Registry public-data overview](https://www.gov.uk/government/publications/hm-land-registry-data/public-data)

### Planned raw-file ledger

The complete annual CSV for each year was downloaded from its official URL and
stored under the canonical local filename below. Timestamps are UTC.

| Year | Canonical raw filename and official URL | Downloaded UTC | Bytes | SHA-256 | Status |
|---:|---|---|---:|---|---|
| 2021 | [`data/raw/hmlr/pp-2021.csv`](https://price-paid-data.publicdata.landregistry.gov.uk/pp-2021.csv) | 2026-11-02 15:03:59 | 223,346,222 | `cf3d843e453b5f9b6168619a2adf6b07dd2cc845594600caeec1960af409f9fe` | Passed |
| 2022 | [`data/raw/hmlr/pp-2022.csv`](https://price-paid-data.publicdata.landregistry.gov.uk/pp-2022.csv) | 2026-11-02 15:04:23 | 187,939,965 | `f007744cb442e74720dace7183f1f1d60aca8f197a44411a3889fab5c4b242d9` | Passed |
| 2023 | [`data/raw/hmlr/pp-2023.csv`](https://price-paid-data.publicdata.landregistry.gov.uk/pp-2023.csv) | 2026-11-02 15:04:46 | 150,416,177 | `7f3bf185480e77347a1b9184ce98457913b74d6b24117030b2389e15e4191272` | Passed |
| 2024 | [`data/raw/hmlr/pp-2024.csv`](https://price-paid-data.publicdata.landregistry.gov.uk/pp-2024.csv) | 2026-11-02 15:05:07 | 162,559,048 | `340547fc31fd1635cf41db7f9ddcaf3c4f6b57d43393597cee42f4e7f45454b9` | Passed |
| 2025 | [`data/raw/hmlr/pp-2025.csv`](https://price-paid-data.publicdata.landregistry.gov.uk/pp-2025.csv) | 2026-11-02 15:05:29 | 172,845,579 | `efa08621a077079f59ac3de66cdb7688323310148c451dac0d0f1d72489f9749` | Passed |

### Acquisition validation summary

| Year | Rows | Minimum transaction date | Maximum transaction date | Category A | Category B |
|---:|---:|---|---|---:|---:|
| 2021 | 1,282,171 | 2021-01-01 | 2021-12-31 | 1,087,050 | 195,121 |
| 2022 | 1,077,406 | 2022-01-01 | 2022-12-31 | 910,056 | 167,350 |
| 2023 | 861,782 | 2023-01-01 | 2023-12-31 | 708,480 | 153,302 |
| 2024 | 932,214 | 2024-01-01 | 2024-12-31 | 764,348 | 167,866 |
| 2025 | 992,278 | 2025-01-01 | 2025-12-31 | 822,654 | 169,624 |
| **Total** | **5,145,851** | **2021-01-01** | **2025-12-31** | **4,292,588** | **853,263** |

All five files passed the following streaming checks: 16 fields per record,
positive integer price, valid transaction date confined to the file year,
recognised property-type codes, and recognised category codes. The files total
897,106,991 bytes. Machine-readable acquisition evidence is stored locally at
`data/raw/hmlr/acquisition_manifest.json`.

### Variables required

- Transaction unique identifier
- Sale price
- Date of transfer
- Postcode
- Property type
- Old/new indicator
- Tenure/duration
- PAON and SAON
- Street, locality, town/city, district and county
- Price Paid Data category type

The annual files are headerless. The ingestion code must assign the official
column order and retain the original values before decoding them.

### Primary sample use

- Retain transactions dated from 1 January 2021 through 31 December 2025.
- Restrict the preferred sample to standard category-A residential sales.
- Use postcode and the Greater London boundary/borough lookup to determine the
  geographic sample rather than relying only on free-text locality fields.
- Preserve category-B observations for a documented comparison sample only.

### Known limitations

- Transactions appear only after registration and can be revised later.
- The data excludes sales that were not for value and other documented classes.
- It does not contain floor area, bedrooms or precise property coordinates.
- A property may appear more than once if it sold repeatedly.
- Historic postcodes may be reallocated and are not retrospectively changed.
- The publisher does not guarantee that recorded price represents true market
  value or that the data is error-free.
- Address fields incorporate third-party rights and are not covered in every use
  solely by the Open Government Licence.

### Required attribution

> Contains HM Land Registry data © Crown copyright and database right 2021.
> This data is licensed under the Open Government Licence v3.0.

Before public release, re-check the official page for the current attribution
wording and restrictions applying to address fields.

## 2. Domestic EPC bulk data (`EPC-DOM`)

### Official source

- [Get energy performance of buildings data](https://get-energy-performance-data.communities.gov.uk/)

The service provides domestic and non-domestic bulk certificate data for
England and Wales. Bulk download requires a GOV.UK One Login. The data includes
certificates registered since 2008, including expired and superseded records.

### Planned raw-file record

| Canonical location | Access action | Downloaded UTC | Bytes | SHA-256 | Status |
|---|---|---|---:|---|---|
| `data/raw/epc/` | Download the London domestic bulk extract after authenticated sign-in | Pending | Pending | Pending | User-assisted acquisition required |

Authenticated-download and registration instructions are documented in
`docs/EPC_DOWNLOAD_HANDOFF.md`. The local validation command is implemented in
`scripts/register_epc.py`; no credential or API key is stored by the project.

The original provider filenames and archive structure will be retained within
the directory. Extraction must not modify the downloaded archive.

### Variables required

- Lodgement date
- Inspection date
- Address fields and postcode
- Unique property reference number, if provided and permitted
- Total floor area
- Property type and built form
- Construction age band
- Number of habitable rooms, where available
- Current energy-efficiency rating
- Local authority code

### Known limitations

- Not every sold property has a disclosed or matchable certificate.
- A property can have multiple certificates; the matching process must select a
  defensible record relative to the sale date.
- Addresses can differ from Land Registry formatting.
- Certificates can be expired, superseded, erroneous or opted out of disclosure.
- Matching on address may create false positives, especially for flats.
- Match rates may differ systematically by property type, age and borough.

The licence and attribution wording shown during authenticated download must be
captured verbatim in this manifest before the dataset is used.

## 3. ONS Postcode Directory (`ONSPD`)

### Official sources

- [ONS postcode products](https://www.ons.gov.uk/methodology/geography/geographicalproducts/postcodeproducts)
- [ONS Open Geography Portal](https://geoportal.statistics.gov.uk/)

ONS releases postcode products quarterly. The August 2026 ONSPD CSV collection
was the latest complete edition available when Phase 2 was executed.

### Raw-file record

| Canonical location | Edition | Downloaded UTC | Bytes | SHA-256 | Status |
|---|---|---|---:|---|---|
| `data/raw/ons_postcodes/ONSPD_AUG_2026.zip` | August 2026 | 2026-11-07 06:59:17 | 253,928,895 | `ab51f1e82bd5beeb1089c3732ea6e11d62eb5693d619e2c4f4dd8c4baaa69293` | Passed |

The archive contains 172 CSV members. Validation confirmed postcode, British
National Grid coordinates, latitude/longitude, 2021 LSOA and local-authority
fields. The September 2026 header correction uses `east1m`, `north1m`,
`lsoa21cd` and `lad26cd` as the relevant field names.

### Variables required

- Normalised postcode
- Postcode status/termination date
- British National Grid easting and northing
- Latitude and longitude
- 2021 LSOA code
- Local authority district code
- Region code
- Index of Multiple Deprivation rank, if retained from the product

### Known limitations

- The directory is a snapshot, whereas transactions span five years.
- Terminated and newly created postcodes require explicit handling.
- Coordinates generally represent postcode centroids, not individual buildings.
- Some coordinates and fields carry Ordnance Survey and Royal Mail rights.
- A current geography lookup can classify an older transaction using geography
  definitions that did not exist on its transaction date.

## 4. London statistical and administrative boundaries

### `GLA-LSOA`: LSOA 2021 boundaries

- [Statistical GIS Boundary Files for London](https://data.london.gov.uk/dataset/statistical-gis-boundary-files-for-london-20od9)

Planned file: the London LSOA 2021 boundary ZIP published by the Greater London
Authority. The page identifies an October 2024 LSOA 2021 package grouped by
borough.

### `GLA-BND`: Greater London and borough boundaries

- [Statistical GIS Boundary Files for London](https://data.london.gov.uk/dataset/statistical-gis-boundary-files-for-london-20od9)
- [London Boroughs](https://data.london.gov.uk/dataset/london-boroughs-e55pw)

The borough GeoPackage is published in British National Grid (`EPSG:27700`). The
Greater London polygon will define the study area; borough polygons will support
validation, mapping and alternative fixed effects.

### Planned raw-file ledger

| ID | Canonical location | Downloaded UTC | Bytes | SHA-256 | Status |
|---|---|---|---:|---|---|
| GLA-LSOA | `data/external/boundaries/lsoa_2021_london/` | Pending | Pending | Pending | Not acquired |
| GLA-BND | `data/external/boundaries/london_admin/` | Pending | Pending | Pending | Not acquired |

### Variables required

- LSOA or borough code
- LSOA or borough name
- Polygon geometry
- Dataset edition/effective date

### Known limitations

- Boundary vintages must be consistent with the postcode lookup.
- Generalised boundaries are appropriate for mapping but can create small
  differences in point-in-polygon assignment near borders.
- Crown, National Statistics and Ordnance Survey attribution must follow the
  wording supplied with each downloaded product.

## 5. Transport station data

### `TFL-STN`: TfL station locations

- [TfL Unified API documentation](https://tfl.gov.uk/info-for/open-data-users/api-documentation)
- [TfL open-data users page](https://tfl.gov.uk/info-for/open-data-users/)
- [TfL data-source statement](https://tfl.gov.uk/corporate/data-sources)

TfL documents a geocoded KML station-location feed covering most Underground,
DLR and London Overground stations. The Unified API may be used to validate
station identity, mode and operational status.

### `NAPTAN`: primary rail and metro access-point source

The Department for Transport NaPTAN API provides the reproducible primary
source. The acquired extract is ATCO area 490 (London). It contains 21,295
access points: 641 metro/Underground access points (`TMU`), 551 rail access
points (`RSE`), 20,033 bus/coach access points and 70 other points. Phase 5 will
retain the relevant active rail-based stop types and resolve interchange
duplicates.

### Raw-file ledger

| ID | Canonical location | Downloaded UTC | Bytes | SHA-256 | Status |
|---|---|---|---:|---|---|
| TFL-STN | `data/raw/transport/tfl/` | — | — | — | Deferred; live feed requires registration |
| NAPTAN | `data/raw/transport/naptan/naptan-london-490.csv` | 2026-11-07 06:58:56 | 4,509,616 | `38e13d6641ce306a9a39aa5d5ea7c5fd7e7e0a438b7833f3f82dd17aba095fad` | Passed |

### Variables required

- Stable station or stop identifier
- Station name
- Longitude and latitude
- Transport mode
- Lines served, where available
- Operational status
- Opening and closure dates, where reliable
- Data-source identifier

### Known limitations

- TfL's station KML covers most, not necessarily all, relevant stations.
- Interchanges can be represented by multiple platforms, modes or stop points.
- Current feeds do not automatically reconstruct the network for each historic
  transaction date.
- Opening dates require a separate verified source or explicit limitation.
- Straight-line distance does not measure walking distance, service frequency,
  fares, reliability or destination accessibility.

## 6. Consumer Price Index (`ONS-CPI-D7BT`)

### Official source

- [CPI index 00: all items, 2015=100](https://www.ons.gov.uk/economy/inflationandpriceindices/timeseries/d7bt/mm23)

The official D7BT monthly series will support a constant-price robustness
outcome. The acquired file contains all 60 monthly observations from January
2021 through December 2025 and identifies its release date as 21 October 2026.

| Canonical location | Downloaded UTC | Bytes | SHA-256 | Status |
|---|---|---:|---|---|
| `data/raw/inflation/ons-cpi-d7bt.csv` | 2026-11-07 06:58:45 | 11,950 | `05bf2ec5459e46961aa994c2cbfdd2abcef5c1591b99659358a414652966bee6` | Passed |

The later modelling stage must state the reference month used to express real
prices and apply the index by transaction month rather than annual average.

## 7. Optional neighbourhood controls

### English Indices of Deprivation 2019 (`IMD19`)

- [English Indices of Deprivation 2019](https://www.gov.uk/government/statistics/english-indices-of-deprivation-2019)

The index may be used as a time-invariant neighbourhood control or descriptive
variable. It measures relative area deprivation and must not be interpreted as
an individual household characteristic. Its 2019 vintage predates much of the
study period and its 2011-LSOA geography must be reconciled carefully with 2021
LSOA fixed effects.

Status: optional and not yet acquired.

## Acquisition and integrity protocol

For every acquired file, the acquisition code must:

1. Download to a temporary filename inside the intended source directory.
2. Verify a successful response and non-zero file size.
3. Preserve the original provider file or archive unchanged.
4. Calculate a SHA-256 checksum.
5. Record the final source URL, UTC timestamp, byte size and checksum here.
6. Record any provider version, edition or last-updated date.
7. Validate the expected schema before processing.
8. Write derived data only to `data/interim/` or `data/processed/`.

If a provider revises a source, the new file must be stored as a new version;
the prior raw file and its manifest entry must not be silently replaced.

## Publication and attribution checklist

Before publishing the repository or report:

- Reconfirm every licence against the downloaded edition.
- Include HM Land Registry's required attribution.
- Include the applicable ONS, Crown, Ordnance Survey and Royal Mail notices.
- Include TfL attribution and comply with its open-data terms.
- Do not redistribute EPC data unless the downloaded licence permits it.
- Do not commit raw or address-level data to the public repository.
- Publish aggregated maps in a way that does not expose unnecessary address-level
  information.

