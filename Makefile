# CardCause — pipeline entry points (PLAN §5.1). Every target runs through uv's
# project-local .venv. Targets for later days are added as those days are built.

UV  := uv run
PY  := $(UV) python -m

.PHONY: help setup download ingest profile test lint format all

help:
	@echo "make setup      create .venv, install deps, create .env and folders"
	@echo "make download   download archive ZIPs (ONLY='16' for a subset) + MANIFEST.csv"
	@echo "make ingest     load ZIPs into raw.complaints, build stg.complaints   [after schema approval]"
	@echo "make profile    profile.json + profiling notebook                    [after schema approval]"
	@echo "make test       pytest"
	@echo "make lint       ruff check + format check"

setup:
	uv sync
	@test -f .env || (cp .env.example .env && echo "created .env from .env.example")
	mkdir -p data/raw data/interim db reports/metrics reports/figures

download:
	$(PY) rca.download $(if $(ONLY),--only $(ONLY),)

ingest:
	@echo "ingest is not built yet: waiting for the Day-1 schema approval" && exit 1

profile:
	@echo "profile is not built yet: waiting for the Day-1 schema approval" && exit 1

test:
	$(UV) pytest

lint:
	$(UV) ruff check src tests
	$(UV) ruff format --check src tests

format:
	$(UV) ruff format src tests
	$(UV) ruff check --fix src tests

all: download ingest profile test
