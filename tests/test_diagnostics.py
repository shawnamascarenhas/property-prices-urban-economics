"""Tests for robustness sample and exposure construction."""

from __future__ import annotations

import pandas as pd

from urban_property.diagnostics import (
    RobustnessSpec,
    exposure_design,
    property_controls,
    select_sample,
)


def test_select_sample_applies_subgroup_rules() -> None:
    frame = pd.DataFrame(
        {
            "base_model_sample": [True, True, True, False],
            "property_type": ["flat_maisonette", "terraced", "detached", "flat_maisonette"],
            "new_build": [False, True, False, False],
            "transaction_year": [2022, 2023, 2025, 2024],
        }
    )

    assert len(select_sample(frame, "flats")) == 1
    assert len(select_sample(frame, "houses")) == 2
    assert len(select_sample(frame, "existing_only")) == 2
    assert len(select_sample(frame, "early")) == 2
    assert len(select_sample(frame, "late")) == 1


def test_distance_band_design_uses_over_2000m_as_reference() -> None:
    frame = pd.DataFrame(
        {
            "station_distance_band": [
                "0-250m",
                "250-500m",
                "500-800m",
                "800-1200m",
                "1200-2000m",
                "2000m+",
            ]
        }
    )
    spec = RobustnessSpec("test", "Test", "log_sale_price", "distance_bands")

    design, primary_terms = exposure_design(frame, spec)

    assert "distance_band_2000m+" not in design
    assert primary_terms == design.columns.tolist()
    assert design.shape == (6, 5)
    assert design.iloc[-1].sum() == 0


def test_house_controls_omit_one_property_type_baseline() -> None:
    frame = pd.DataFrame(
        {
            "property_type": ["terraced", "semi_detached", "detached"],
            "new_build": [False, True, False],
            "tenure": ["freehold", "freehold", "leasehold"],
        }
    )

    controls = property_controls(frame)

    assert "property_type_terraced" not in controls
    assert {
        "property_type_semi_detached",
        "property_type_detached",
    }.issubset(controls.columns)
