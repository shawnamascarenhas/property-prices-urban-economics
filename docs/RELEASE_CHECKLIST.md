# Portfolio Release Checklist

## Phase 13 outcome

The repository is packaged as a reviewable portfolio project. Source code,
documentation, validated analytical outputs, figures, audits and the final PDF
are retained. Raw, interim and processed source data remain excluded because
they are large and subject to their original publication terms.

## One-command verification

```bash
source .venv/bin/activate
make release-check
```

This command refreshes the release manifest, lints source, scripts, application
and tests, runs the automated test suite, then verifies artifact checksums and
the preferred result.

## Included reviewer artifacts

- Portfolio README and frozen research specification
- Data-source, cleaning, geography, feature, model and diagnostic documentation
- Tidy descriptive, regression, robustness and diagnostic tables
- Machine-readable audit JSON
- Static figures and maps required by the dashboard and report
- Twelve-page research-report PDF
- Interactive Streamlit application
- Citation metadata, MIT software licence and changelog

## Excluded data

The following remain ignored:

- Raw HM Land Registry and reference-source downloads
- Interim and analysis-ready Parquet datasets
- Authenticated EPC data, which were not available for this release
- Local virtual environments, caches and temporary PDF renders

The acquisition and transformation scripts allow authorised users to reproduce
the analytical data from the documented sources.

## Before publishing to a remote repository

1. Create the destination repository and add its URL to `CITATION.cff`.
2. Review source-data attribution and licences in `docs/DATA_SOURCES.md`.
3. Confirm no raw, authenticated or credential-bearing data are staged.
4. Run `make release-check` from a clean environment.
5. Launch `make app` and verify the dashboard on the target host.
