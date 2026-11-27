# Public Transport Accessibility and Residential Property Prices in London

## Executive summary

This study combines 448,455 Greater London residential transactions from
2021-2025 with official postcode geography, London transport access points and
consumer-price data. The unadjusted price difference for properties within 800
metres of a station is 10.84%. After property controls, transaction-month
effects and LSOA fixed effects, the preferred estimate is 0.53% (95% confidence
interval -0.35% to 1.41%; p=0.237).

The large reduction after fine geographic adjustment indicates substantial
neighbourhood confounding. Core 800-metre robustness estimates remain close to
zero, while replacing LSOA effects with borough effects produces 8.46%.
Diagnostics identify heteroskedasticity, functional-form limitations and modest
residual spatial dependence. Results are therefore interpreted as conditional
associations, not causal transport effects.

The complete visually verified report is generated with `make report` and is
stored at `output/pdf/property_prices_urban_economics_report.pdf`.

## Research question

How is proximity to rail-based public transport associated with residential
sale prices in Greater London after controlling for observable property
characteristics, neighbourhood and transaction date?

## Report structure

1. Motivation and research context
2. Data sources and sample construction
3. Descriptive analysis
4. Econometric methodology
5. Main results
6. Diagnostics and robustness checks
7. Limitations
8. Conclusion

All estimates are described as conditional associations rather than causal
effects because no separate causal identification strategy is established.
