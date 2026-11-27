# Domestic EPC Download Handoff

Step 6 requires an authenticated bulk download from the UK government's
[Get energy performance of buildings data](https://get-energy-performance-data.communities.gov.uk/)
service. GOV.UK One Login is required. Do not share login credentials, email
links or API keys with the project.

## Download selection

After signing in:

1. Choose domestic Energy Performance Certificates.
2. Prefer the Greater London or London-local-authority bulk extract if the
   service offers a geographic selection.
3. Otherwise download the complete domestic certificate bulk archive.
4. Include certificates rather than recommendations; recommendations are not
   required for the hedonic model.
5. Preserve the provider ZIP file exactly as downloaded.
6. Record or retain the licence and data-protection terms displayed during the
   download.

The extract should contain certificate-level fields including postcode, address,
lodgement date, total floor area, property type and current energy rating.

## Registration command

Place the downloaded ZIP or CSV in:

```text
data/raw/epc/inbox/
```

Then activate the project environment and run:

```bash
source .venv/bin/activate
python scripts/register_epc.py data/raw/epc/inbox/NAME_OF_DOWNLOAD.zip
```

Multiple local-authority files can be registered together:

```bash
python scripts/register_epc.py data/raw/epc/inbox/*.zip
```

The registration command:

- preserves the supplied raw file byte-for-byte;
- rejects unsafe archive paths;
- locates the certificate CSV;
- checks required modelling fields;
- counts certificate records;
- profiles missing postcodes and floor areas;
- records the lodgement-date range;
- calculates a SHA-256 checksum; and
- writes `data/raw/epc/archives/acquisition_manifest.json`.

Raw EPC files and address-level records are ignored by Git and must not be
published unless the downloaded licence expressly permits redistribution.

