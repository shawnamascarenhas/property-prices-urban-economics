# Robustness Analysis

## Purpose

Phase 9 tests whether the preferred Phase 8 association is sensitive to the
price outcome, station-distance definition, transaction sample, time controls,
or geographic fixed effects. These checks diagnose model dependence; they do
not turn the estimates into causal effects.

## Execution

```bash
source .venv/bin/activate
make robustness
```

## Design

Fourteen specifications were estimated. Unless a row states otherwise, each
uses log nominal sale price, the full base sample, property-type, new-build and
tenure controls, transaction-month and 2021 LSOA fixed effects, and standard
errors clustered by LSOA.

| Check | Estimated association | 95% confidence interval | p-value |
|---|---:|---:|---:|
| Primary: within 800 m | 0.53% | −0.35% to 1.41% | 0.237 |
| Real 2024 price | 0.53% | −0.35% to 1.41% | 0.237 |
| Within 400 m | −1.25% | −2.09% to −0.41% | 0.004 |
| Within 1,000 m | 0.82% | −0.25% to 1.90% | 0.133 |
| Flats only, within 800 m | 0.79% | −0.73% to 2.32% | 0.309 |
| Houses only, within 800 m | 0.60% | −0.30% to 1.51% | 0.189 |
| Exclude new builds, within 800 m | 0.58% | −0.31% to 1.49% | 0.204 |
| 2021–2023, within 800 m | 0.50% | −0.42% to 1.44% | 0.287 |
| 2024–2025, within 800 m | 0.47% | −0.60% to 1.56% | 0.388 |
| Borough rather than LSOA effects | 8.46% | 7.06% to 9.88% | <0.001 |
| Quarter rather than month effects | 0.53% | −0.35% to 1.41% | 0.239 |

Nominal and real-price estimates are identical because CPI varies by month and
is therefore absorbed by the transaction-month fixed effects. The continuous
distance model estimates 1.09% per additional kilometre (95% CI −0.76% to
2.97%; p=0.251). In the log-distance model, the coefficient is `0.01685`
(p<0.001): a 1% increase in distance corresponds to approximately a 0.0168%
price increase, conditional on the model. Distance-band estimates relative to
more than 2,000 metres all have confidence intervals containing zero.

## Interpretation

The principal 800 m result is stable across inflation adjustment, dwelling
subgroups, exclusion of new builds, early and late periods, and quarterly time
effects. These estimates range from 0.47% to 0.79%, and none is statistically
distinguishable from zero at the 5% level.

Two results warrant care. First, the within-400 m estimate is negative and
statistically significant, while the broader thresholds are small and
positive; the distance-band model does not show a monotonic gradient. Second,
replacing fine LSOA effects with coarse borough effects increases the estimate
to 8.46%. This large change indicates that neighbourhood-level confounding is
substantively important and supports retaining LSOA effects as the preferred
specification.

## Outputs

- `outputs/tables/robustness/robustness_coefficients.csv`
- `outputs/tables/robustness/robustness_summary.csv`
- `outputs/tables/robustness/robustness_main_effects.csv`
- `outputs/figures/models/robustness_binary_effects.png`
- `outputs/models/robustness_audit.json`

## Limitations

- Robustness across specifications is not evidence of causal identification.
- The alternative distance measures remain based on current station geography.
- EPC attributes remain unavailable, so floor area, energy efficiency, age and
  other dwelling-quality measures are not controlled.
- Testing multiple alternatives increases the chance of isolated statistically
  significant results; emphasis should remain on the overall pattern.
