"""Run Phase 10 diagnostics for the preferred hedonic model."""

from pathlib import Path

from urban_property.model_diagnostics import run_diagnostics


def main() -> None:
    audit = run_diagnostics(
        Path("data/processed/london_model_base.parquet"), Path("outputs")
    )
    print(f"Diagnosed {audit['observations']:,} observations")
    print(f"Maximum VIF: {audit['maximum_vif']:.2f}")
    spatial = audit["spatial_autocorrelation"]
    print(
        f"Residual Moran's I: {spatial['moran_i']:.4f} "
        f"(permutation p={spatial['permutation_p_value_two_sided']:.3f})"
    )
    print("Audit: outputs/models/diagnostics_audit.json")


if __name__ == "__main__":
    main()
