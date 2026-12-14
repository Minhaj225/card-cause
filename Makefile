# CardCause — pipeline entry points (PLAN §5.1). Every target runs through uv's
# project-local .venv. Targets for later days are added as those days are built.

UV  := uv run
PY  := $(UV) python -m

.PHONY: help setup download ingest profile test lint format all

help:
	@echo "make setup      create .venv, install deps, create .env and folders"
	@echo "make download   download archive ZIPs (ONLY='16' for a subset) + MANIFEST.csv"
	@echo "make ingest     load ZIPs into raw.complaints, build stg.complaints "
	@echo "make profile    profile.json + profiling notebook                  "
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

test:
	$(UV) pytest

lint:
	$(UV) ruff check src tests
	$(UV) ruff format --check src tests

format:
	$(UV) ruff format src tests
	$(UV) ruff check --fix src tests

all: download ingest profile test
