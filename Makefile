.PHONY: help check-structure install test lint verify-environment acquire-hmlr acquire-reference register-epc clean-transactions build-geography build-transport build-model-data descriptive estimate-models robustness diagnostics report release-check app

help:
	@echo "Available targets:"
	@echo "  check-structure  Validate the Step 2 repository scaffold"
	@echo "  install          Install the project with development dependencies"
	@echo "  test             Run automated tests"
	@echo "  lint             Run Ruff checks"
	@echo "  verify-environment  Verify required package imports"
	@echo "  acquire-hmlr     Download and validate 2021-2025 Price Paid Data"
	@echo "  acquire-reference  Download and validate ONSPD, NaPTAN, and ONS CPI"
	@echo "  register-epc     Register EPC_INPUT authenticated bulk download"
	@echo "  clean-transactions  Clean HMLR annual files into interim Parquet"
	@echo "  build-geography  Join ONSPD geography and retain Greater London"
	@echo "  build-transport  Construct rail-station accessibility features"
	@echo "  build-model-data  Create base modelling dataset and real-price outcomes"
	@echo "  descriptive      Generate Phase 7 descriptive tables and figures"
	@echo "  estimate-models  Estimate Phase 8 sequential hedonic models"
	@echo "  robustness       Run Phase 9 robustness specifications"
	@echo "  diagnostics      Run Phase 10 preferred-model diagnostics"
	@echo "  report           Build the Phase 11 portfolio research report PDF"
	@echo "  release-check    Build and validate the Phase 13 portfolio release"
	@echo "  app              Launch the Streamlit research platform"

check-structure:
	@test -f README.md
	@test -f LICENSE
	@test -f requirements.txt
	@test -f pyproject.toml
	@test -f config/project.yaml
	@test -d data/raw
	@test -d data/interim
	@test -d data/processed
	@test -d data/external
	@test -d notebooks
	@test -d src/urban_property
	@test -d tests
	@test -d outputs/figures
	@test -d outputs/maps
	@test -d outputs/models
	@test -d outputs/tables
	@test -d report
	@test -d docs
	@test -f app/streamlit_app.py
	@test -f data/data_dictionary.csv
	@test -f report/research_report.md
	@echo "Repository scaffold is valid."

install:
	python -m pip install -e '.[dev]'

test:
	python -m pytest

lint:
	python -m ruff check src scripts app tests

verify-environment:
	python -c "import numpy, pandas, pyarrow; print('Tabular imports succeeded.')"
	python -c "import geopandas, pyogrio, pyproj, shapely; print('Geospatial imports succeeded.')"
	python -c "import scipy, sklearn, statsmodels; print('Modelling imports succeeded.')"
	python -c "import folium, mapclassify, matplotlib, plotly, seaborn, streamlit; print('Visualisation imports succeeded.')"
	python -c "import jupyterlab, nbformat, pandera, rapidfuzz, yaml; print('Workflow imports succeeded.')"

acquire-hmlr:
	python scripts/acquire_hmlr.py

acquire-reference:
	python scripts/acquire_reference_data.py

register-epc:
	@test -n "$(EPC_INPUT)" || (echo "Set EPC_INPUT to a domestic EPC ZIP or CSV file"; exit 2)
	python scripts/register_epc.py "$(EPC_INPUT)"

clean-transactions:
	python scripts/clean_transactions.py

build-geography:
	python scripts/build_geography.py

build-transport:
	python scripts/build_transport_features.py

build-model-data:
	python scripts/build_model_dataset.py

descriptive:
	python scripts/descriptive_analysis.py

estimate-models:
	python scripts/estimate_models.py

robustness:
	python scripts/robustness_analysis.py

diagnostics:
	python scripts/model_diagnostics.py

report:
	python scripts/build_research_report.py

release-check:
	python scripts/validate_release.py --write-manifest
	python -m ruff check src scripts app tests
	python -m pytest -q
	python scripts/validate_release.py

app:
	streamlit run app/streamlit_app.py

