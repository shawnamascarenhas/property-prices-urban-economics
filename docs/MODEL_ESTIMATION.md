# Sequential Hedonic Model Estimates

## Purpose

Phase 8 estimates the preregistered sequence of hedonic regressions for the
natural logarithm of residential sale price. The primary exposure is whether a
transaction lies within 800 metres of a rail-based station complex.

## Execution

```bash
source .venv/bin/activate
make estimate-models
```

## Specifications

| Model | Specification |
|---|---|
| M1 | Within-800 m indicator only |
| M2 | M1 plus property type, new-build status and tenure |
| M3 | M2 plus transaction-month effects |
| M4 preferred | M3 plus 2021 LSOA fixed effects |

Every model uses standard errors clustered by 2021 LSOA. M4 absorbs month and
LSOA effects through alternating within-group projections rather than creating
thousands of dense dummy variables. The algorithm converged in nine iterations
with a final maximum change of approximately `8.3e-12`.

Reference categories are flats/maisonettes, leasehold, existing property and
more than 800 metres from a station. M3's reference month is January 2021.

## Primary results

| Model | Estimated difference | 95% confidence interval | p-value |
|---|---:|---:|---:|
| M1 unadjusted | 10.84% | 8.80% to 12.92% | <0.001 |
| M2 property controls | 25.11% | 22.74% to 27.52% | <0.001 |
| M3 plus month effects | 24.89% | 22.54% to 27.29% | <0.001 |
| M4 plus LSOA fixed effects | 0.53% | −0.35% to 1.41% | 0.237 |

The preferred coefficient is `0.005273` with an LSOA-clustered standard error
of `0.004461`.

## Interpretation

The large movement across specifications is substantive evidence of
confounding:

- Property-type adjustment increases the estimate because station-proximate
  transactions contain many more flats, which have lower raw prices than
  houses.
- Month controls make little difference to that coarse adjusted result.
- Fine LSOA controls reduce the estimate to approximately one-half of one
  percent, with a confidence interval containing zero.

The preferred result should be stated as:

> After controlling for observed property type, tenure, new-build status,
> transaction month and LSOA fixed effects, properties within 800 metres of a
> station sold for an estimated 0.53% more than properties farther away. The
> 95% confidence interval ranges from −0.35% to 1.41%, and the estimate is not
> statistically distinguishable from zero at conventional levels.

This remains a conditional association, not a causal transport effect.

## Model fit

All models use 448,455 observations and 4,993 LSOA clusters. M1–M3 report
ordinary levels R². M4 reports within R² after month and LSOA absorption, so it
must not be compared mechanically with the levels R² values.

## Outputs

- `outputs/tables/models/regression_coefficients.csv`
- `outputs/tables/models/model_summary.csv`
- `outputs/tables/models/within_800m_effects.csv`
- `outputs/figures/models/within_800m_model_sequence.png`
- `outputs/models/model_estimation_audit.json`

## Limitations

- Floor area, bedrooms, construction age and detailed dwelling quality remain
  omitted until the EPC extension is available.
- LSOA fixed effects control for time-invariant differences between small areas
  but not property-level unobservables or changing local conditions.
- Current station geography is applied to transactions from 2021–2025.
- Station placement and household/property sorting are not random.
- Statistical insignificance does not prove the true association is exactly
  zero; the confidence interval describes the range supported by this model.
