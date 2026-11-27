# Interactive Research Platform

## Purpose

Phase 12 converts the validated analytical outputs into a portfolio-ready
Streamlit application. The interface reads the generated CSV, JSON, PNG and PDF
artifacts directly, so it remains aligned with the reproducible pipeline rather
than maintaining a separate set of manually entered results.

## Launch

```bash
source .venv/bin/activate
make app
```

Streamlit prints the local browser address after startup.

## Experience

The platform contains six research sections:

1. **Executive overview** - headline sample statistics, the preferred estimate
   and the sequential model comparison.
2. **Market evidence** - interactive transaction, price, distance and
   property-type charts.
3. **Econometric models** - confidence intervals, model estimates and fit
   statistics.
4. **Robustness** - comparable alternative specifications and a selectable
   detailed-results table.
5. **Diagnostics** - VIF, heteroskedasticity, functional-form, influence and
   spatial-residual evidence.
6. **Research files** - phase status, reproduction commands and downloads for
   the report and main model tables.

## Interpretation guardrails

The executive view, sidebar, robustness section and footer explicitly describe
the estimates as conditional associations rather than causal effects. The
preferred confidence interval and p-value are shown alongside the point
estimate. The borough-versus-LSOA sensitivity is highlighted because it is the
clearest evidence of geographic confounding.

## Validation

- Streamlit's component testing framework executes the complete application.
- The regression test requires six tabs, eight metrics, at least six data
  tables, at least seven Plotly charts and no application exceptions.
- A local live-server check verifies the Streamlit health endpoint and HTTP
  response.
