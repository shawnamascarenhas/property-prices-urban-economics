"""Tests for Phase 10 diagnostic helpers."""

import numpy as np

from urban_property.model_diagnostics import moran_knn, variance_inflation_factors


def test_vif_is_one_for_orthogonal_regressors() -> None:
    x = np.array([[1.0, 1.0], [1.0, -1.0], [-1.0, 1.0], [-1.0, -1.0]])
    result = variance_inflation_factors(x, ["a", "b"])
    assert np.allclose(result["vif"], 1.0)


def test_moran_knn_returns_finite_reproducible_result() -> None:
    coordinates = np.column_stack([np.arange(12), np.zeros(12)])
    values = np.linspace(-1, 1, 12)
    first = moran_knn(values, coordinates, neighbours=2, permutations=19, seed=7)
    second = moran_knn(values, coordinates, neighbours=2, permutations=19, seed=7)
    assert first == second
    assert np.isfinite(first["moran_i"])
    assert 0 < first["permutation_p_value_two_sided"] <= 1
