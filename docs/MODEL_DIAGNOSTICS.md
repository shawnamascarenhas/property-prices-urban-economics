# Preferred-Model Diagnostics

## Purpose

Phase 10 evaluates the reliability and limitations of the preferred hedonic
specification from Phase 8. The diagnostics use the same 448,455 transactions,
property controls, transaction-month effects and LSOA effects. They diagnose
statistical behaviour; they do not establish causal identification.

## Execution

```bash
source .venv/bin/activate
make diagnostics
```

## Results

### Data completeness

The variables required by the base model have no missing values in the final
London sample. All 448,455 records are base-model eligible. No records have EPC
controls because the authenticated EPC bulk download remains unavailable;
therefore EPC match selection cannot yet be assessed.

### Heteroskedasticity

A Breusch–Pagan-style auxiliary regression of squared within residuals on the
fitted value and its square gives LM=1,589.65 (p<0.001). Conditional residual
variance is not constant. LSOA-clustered standard errors remain appropriate for
the reported main models, although clustering cannot correct misspecification
in the conditional mean.

### Multicollinearity

The largest within-transformed VIF is 8.75 for freehold tenure. Terraced type is
8.73 and semi-detached type is 6.22; the station-proximity VIF is 1.00. Thus the
transport coefficient is not affected by strong linear dependence with the
included core controls, while property-type and tenure coefficients should be
interpreted with more caution.

### Functional form and residual distribution

The RESET-style test using squared and cubed within fitted values rejects the
linear conditional-mean form (F=223.34, p<0.001). The Q–Q plot also shows heavy
tails. With this sample size, small deviations are readily detectable, but the
results still support cautious inference and further enrichment of property
characteristics.

### Influence

The largest approximate Cook's distance based on the core within-transformed
regressors is 0.00123. A total of 23,872 observations exceed the conventional
`4/n` screening threshold, which is extremely small in this dataset. This is a
screening diagnostic only: it excludes the leverage contribution of absorbed
fixed effects. The 100 largest values are provided for audit.

### Spatial residual dependence

An 8-nearest-neighbour Moran's I test on a reproducible 50,000-transaction
sample gives I=0.0766 with a two-sided 499-permutation p-value of 0.002. The
remaining spatial dependence is modest but statistically detectable. The map
therefore displays LSOA residual RMSE—local unexplained dispersion—rather than
LSOA mean residuals, which are mechanically zero after absorbing LSOA effects.

## Implications

- Retain LSOA-clustered inference and avoid treating conventional OLS standard
  errors as valid.
- Do not interpret statistical significance as proof that the functional form
  fully describes property prices.
- Treat the preferred 0.53% estimate as a conditional association with omitted
  dwelling quality and some remaining spatial structure.
- Add EPC attributes and consider richer spatial or nonlinear specifications
  when the authenticated EPC source becomes available.

## Outputs

- `outputs/tables/diagnostics/missing_data_assessment.csv`
- `outputs/tables/diagnostics/sample_coverage.csv`
- `outputs/tables/diagnostics/variance_inflation_factors.csv`
- `outputs/tables/diagnostics/diagnostic_tests.csv`
- `outputs/tables/diagnostics/largest_influence_observations.csv`
- `outputs/tables/diagnostics/lsoa_residual_summary.csv`
- `outputs/figures/diagnostics/residual_distribution.png`
- `outputs/figures/diagnostics/lsoa_residual_map.png`
- `outputs/models/diagnostics_audit.json`
