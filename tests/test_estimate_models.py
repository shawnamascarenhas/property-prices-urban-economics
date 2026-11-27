"""Tests for fixed-effect absorption and clustered OLS estimation."""

from __future__ import annotations

import numpy as np
import statsmodels.api as sm

from urban_property.estimate_models import absorb_two_way, fit_ols_clustered


def test_two_way_absorption_removes_group_means() -> None:
    values = np.array(
        [
            [1.0, 5.0],
            [2.0, 7.0],
            [4.0, 8.0],
            [7.0, 11.0],
            [8.0, 12.0],
            [10.0, 15.0],
        ]
    )
    group_one = np.array([0, 0, 1, 1, 2, 2])
    group_two = np.array([0, 1, 0, 1, 0, 1])
    transformed, iterations, final_change = absorb_two_way(
        values, group_one, group_two
    )
    assert iterations > 0
    assert final_change < 1e-10
    for group in np.unique(group_one):
        assert np.allclose(transformed[group_one == group].mean(axis=0), 0, atol=1e-10)
    for group in np.unique(group_two):
        assert np.allclose(transformed[group_two == group].mean(axis=0), 0, atol=1e-10)


def test_clustered_ols_recovers_known_coefficient() -> None:
    rng = np.random.default_rng(42)
    clusters = np.repeat(np.arange(20), 20)
    exposure = rng.normal(size=len(clusters))
    noise = rng.normal(scale=0.05, size=len(clusters))
    y = 2.0 + 0.3 * exposure + noise
    x = np.column_stack([np.ones(len(exposure)), exposure])

    result = fit_ols_clustered(
        "test", y, x, ["intercept", "exposure"], clusters
    )

    estimate = result.coefficients.set_index("term").loc["exposure", "coefficient"]
    assert abs(estimate - 0.3) < 0.01
    assert result.nobs == 400
    assert result.clusters == 20
    assert 0 < result.r_squared < 1

    reference = sm.OLS(y, x).fit(
        cov_type="cluster", cov_kwds={"groups": clusters, "use_correction": True}
    )
    assert np.allclose(
        result.coefficients["coefficient"], reference.params, rtol=0, atol=1e-12
    )
    assert np.allclose(
        result.coefficients["clustered_standard_error"],
        reference.bse,
        rtol=0,
        atol=1e-12,
    )


def test_absorbed_coefficient_matches_explicit_fixed_effects() -> None:
    rng = np.random.default_rng(7)
    group_one = np.repeat(np.arange(8), 12)
    group_two = np.tile(np.repeat(np.arange(4), 3), 8)
    exposure = rng.normal(size=len(group_one))
    group_one_effect = np.linspace(-1, 1, 8)[group_one]
    group_two_effect = np.array([-0.2, 0.1, 0.3, -0.1])[group_two]
    y = 0.2 * exposure + group_one_effect + group_two_effect + rng.normal(
        scale=0.01, size=len(group_one)
    )
    combined = np.column_stack([y, exposure])
    absorbed, _, _ = absorb_two_way(combined, group_one, group_two)
    within_beta = np.linalg.lstsq(absorbed[:, [1]], absorbed[:, 0], rcond=None)[0][0]

    group_one_dummies = np.eye(8)[group_one][:, 1:]
    group_two_dummies = np.eye(4)[group_two][:, 1:]
    explicit_x = np.column_stack(
        [np.ones(len(y)), exposure, group_one_dummies, group_two_dummies]
    )
    explicit_beta = np.linalg.lstsq(explicit_x, y, rcond=None)[0][1]
    assert abs(within_beta - explicit_beta) < 1e-10
