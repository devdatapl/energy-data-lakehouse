.PHONY: install sample manifest live pipeline test lint dagster dashboard docs clean
install:   ## Dev install
	pip install -e ".[dev,dashboard]"
sample:    ## Regenerate synthetic sample data
	python scripts/generate_sample.py
manifest:  ## Parse the dbt project (Dagster reads target/manifest.json)
	cd dbt && dbt parse --profiles-dir .
pipeline: manifest  ## Run everything once: ingest → dbt build → forecast
	dagster job execute -m energy_lakehouse.definitions -j daily_refresh
live: manifest      ## Same with real SMARD data
	SMARD_SOURCE=smard dagster job execute -m energy_lakehouse.definitions -j daily_refresh
test:
	pytest -v
lint:
	ruff check . && ruff format --check .
dagster: manifest   ## Dagster UI on :3000
	dagster dev -m energy_lakehouse.definitions
dashboard: ## Streamlit on :8501
	streamlit run dashboard/app.py
docs:      ## dbt lineage docs on :8080
	cd dbt && dbt docs generate --profiles-dir . && dbt docs serve --profiles-dir .
clean:
	rm -rf data/lake dbt/target dbt/logs
