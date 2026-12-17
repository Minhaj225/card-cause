# CardCause — pipeline entry points (PLAN §5.1). Every target runs through uv's
# project-local .venv. Targets for later days are added as those days are built.

UV  := uv run
PY  := $(UV) python -m

.PHONY: help setup download ingest profile reading-pack gold-sample label-app taxonomy smoke-test classify-gold validate second-opinion estimate-quota classify-all classify-daily marts spike-rca export-powerbi memo test lint format all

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
	@echo "make classify-gold  label a gold split (SPLIT=dev PROMPT=v1 BATCH=10 RUN=dev-b10 CONFIRM=yes)"
	@echo "make validate       metrics for a run (SPLIT PROMPT BATCH RUN, VS="<run_id> [<run_id> ...]")"
	@echo "make second-opinion Gemini-vs-Groq κ on test (RUN=test-b40 OTHER=test-groq-b5)"
	@echo "make estimate-quota  requests / tokens / days for the labelling frame (no API call)"
	@echo "make classify-all    label core.labelling_frame with the frozen prompt (CONFIRM=yes)"
	@echo "make classify-daily  classify-all with waits after 503 bursts, for one day (D-29)"
	@echo "make marts           build the Day 4 marts + spike decomposition from cached labels"
	@echo "make spike-rca       spike RCA: figures, driver cell, artifact checks (reads marts)"
	@echo "make export-powerbi  Parquet star schema + RECONCILE.md for Power BI (reads marts)"
	@echo "make memo            one-page decision memo: memo.md + memo.pdf (reads marts + metrics)"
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

# Day 3. Test split needs CONFIRM_TEST=yes (frozen prompt only; logged in test_runs.jsonl).
GOLD_ARGS = --split $(or $(SPLIT),dev) $(if $(PROMPT),--prompt $(PROMPT),) \
	$(if $(BATCH),--batch-size $(BATCH),) $(if $(RUN),--run-id $(RUN),) \
	$(if $(CONFIRM_TEST),--confirm-test,)

classify-gold:
	$(PY) rca.classify gold $(GOLD_ARGS) $(if $(CONFIRM),--confirm,)

validate:
	$(PY) rca.validate $(GOLD_ARGS) $(foreach v,$(VS),--vs $(v))

second-opinion:
	$(PY) rca.second_opinion --run $(or $(RUN),test-b40) --other-run $(or $(OTHER),test-groq-b5)

# D-07 option C: the whole frame, run_id 'main', frozen prompt only. Re-run daily until done.
estimate-quota:
	$(PY) rca.classify all --estimate

classify-all:
	$(PY) rca.classify all $(if $(CONFIRM),--confirm,)

classify-daily:
	$(PY) rca.classify_daily

# Day 4: marts from stg + cached labels (no LLM). Refresh after each labelling day.
marts:
	$(PY) rca.marts

spike-rca:
	$(PY) rca.spike_rca

# Day 5: star schema -> powerbi/exports/*.parquet; fails if it doesn't match the marts.
export-powerbi:
	$(PY) rca.export_powerbi

# Day 6: one-page decision memo (memo.template.md + metrics -> memo.md -> memo.pdf).
memo:
	$(PY) rca.memo

test:
	$(UV) pytest

lint:
	$(UV) ruff check src tests powerbi/pbip
	$(UV) ruff format --check src tests powerbi/pbip

format:
	$(UV) ruff format src tests powerbi/pbip
	$(UV) ruff check --fix src tests powerbi/pbip

all: download ingest profile test
