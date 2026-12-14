# CardCause — pipeline entry points (PLAN §5.1). Every target runs through uv's
# project-local .venv. Targets for later days are added as those days are built.

UV  := uv run
PY  := $(UV) python -m

.PHONY: help setup download ingest profile reading-pack gold-sample label-app taxonomy smoke-test test lint format all

help:
	@echo "make setup      create .venv, install deps, create .env and folders"
	@echo "make download   download archive ZIPs (ONLY='16' for a subset) + MANIFEST.csv"
	@echo "make ingest     load ZIPs into raw.complaints, build stg.complaints "
	@echo "make profile    profile.json + profiling notebook                  "
	@echo "make reading-pack  docs/reading_pack.md (100 narratives, disjoint from gold)"
	@echo "make gold-sample   labels/gold_candidates.csv (200 rows, 80 dev / 120 test)"
	@echo "make label-app     start the Streamlit gold-labelling app"
	@echo "make taxonomy      taxonomy/categories.yaml from the APPROVED taxonomy.md"
	@echo "make smoke-test    one 5-row reading-pack batch per provider (PROVIDER=gemini)"
	@echo "make test       pytest"
	@echo "make lint       ruff check + format check"

setup:
	uv sync
	@test -f .env || (cp .env.example .env && echo "created .env from .env.example")
	mkdir -p data/raw data/interim db reports/metrics reports/figures

download:
	$(PY) rca.download $(if $(ONLY),--only $(ONLY),)

ingest:
	$(PY) rca.ingest

profile:
	$(PY) rca.profile
	$(UV) jupyter nbconvert --to notebook --execute --inplace notebooks/01_profiling.ipynb

reading-pack:
	$(PY) rca.sampling reading-pack

gold-sample:
	$(PY) rca.sampling gold

label-app:
	ROUND=$(or $(ROUND),primary) $(UV) streamlit run src/rca/label_app.py

taxonomy:
	$(PY) rca.taxonomy

smoke-test:
	$(PY) rca.llm.smoke $(if $(PROVIDER),--provider $(PROVIDER),)

test:
	$(UV) pytest

lint:
	$(UV) ruff check src tests
	$(UV) ruff format --check src tests

format:
	$(UV) ruff format src tests
	$(UV) ruff check --fix src tests

all: download ingest profile test
