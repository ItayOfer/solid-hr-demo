# Every target that isn't built yet fails on purpose and names the phase that builds it.
# Replace a target's recipe in the PR that builds it.
SHELL := /bin/bash

define pending
	@echo "Not built yet: arrives in $(1). See docs/phases/." >&2; exit 1
endef

.PHONY: help hooks check-tracked doctor lint test sf-ping sf-probe sf-probe-tableau scan-identifiers erd erd-image summary-pdf architecture-image process-image diagrams \
	data load dbt dbt-build dbt-yaml pipeline truth check-warehouse row-counts qa-p2 \
	semantic-inputs semantic-build semantic-live semantic-tableau certify layer-facts eval-questions \
	fresh-clone tableau-check tableau-parity tableau-screenshots tableau-preview tableau-build \
	verify gate-p0 gate-p1 gate-p2 gate-p3 gate-p4 gate-p5 gate-p6 eval

help: ## List the commands
	@grep -E '^[a-z0-9-]+:.*## ' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  %-14s %s\n", $$1, $$2}'

hooks: ## Enable the git pre-commit guard
	chmod +x .githooks/* scripts/hooks/*.sh scripts/guards/*.sh
	git config core.hooksPath .githooks
	@echo "Pre-commit guard enabled."

check-tracked: ## Fail if anything private or secret is tracked
	bash scripts/guards/check-tracked.sh

doctor: ## Check tools and configuration (never prints secrets)
	uv run python scripts/doctor.py

lint: ## Ruff lint and format check
	uv run ruff check .
	uv run ruff format --check .

test: ## Unit tests that need no Snowflake, Tableau or LLM
	uv run pytest -m "not snowflake and not tableau and not llm"

sf-ping: ## Connect to Snowflake and print user, role, warehouse, schema, method
	uv run python scripts/sf/ping.py

sf-probe: ## Probe what we may do inside ASSIGNMENT_ITAY, then clean up
	uv run python scripts/sf/probe.py

sf-probe-tableau: ## Create or drop the Tableau probe table (ACTION=create|drop)
	uv run python scripts/sf/probe_tableau.py $(ACTION)

scan-identifiers: ## Fail if an account identifier appears anywhere public (Snowflake; the Tableau site outside ADR-017's two links)
	uv run python scripts/gates/scan_identifiers.py

erd: ## Write docs/erd.md from spec/schema.yml
	uv run python -m hr_datagen.erd

erd-image: ## Draw the ERD pictures for the summary into deliverables/
	uv run python scripts/docs/erd_image.py

summary-pdf: ## Render deliverables/summary.md as deliverables/summary.pdf (P6-T3, ADR-017)
	uv run python scripts/docs/summary_pdf.py

architecture-image: ## Draw docs/architecture.png, the system design (P6-T5)
	uv run python scripts/docs/architecture_image.py

process-image: ## Draw docs/process.png, the development lifecycle (P6-T5)
	uv run python scripts/docs/process_image.py

diagrams: ## Draw the ETL and semantic-layer pictures in docs/
	uv run python scripts/docs/pipeline_image.py
	uv run python scripts/docs/semantic_images.py

data: ## Generate Parcelo's source files from the seed into data/out
	uv run python -m hr_datagen.generate

load: ## Load data/out into the raw_ tables in Snowflake
	uv run python scripts/sf/load_raw.py

dbt: ## Run dbt in pipeline/ through the named connection: make dbt ARGS="build --select ..."
	uv run python scripts/sf/run_dbt.py $(ARGS)

dbt-build: ## Build every dbt model and run every dbt test
	uv run python scripts/sf/run_dbt.py build

dbt-yaml: ## Write dbt's descriptions and tests from spec/schema.yml
	uv run python -m hr_datagen.dbt_yaml

pipeline: ## From the seed to the marts: data, load, dbt-build
	$(MAKE) --no-print-directory data
	$(MAKE) --no-print-directory load
	$(MAKE) --no-print-directory dbt-build

truth: ## Planted facts and rates, recomputed from the marts (G5)
	uv run python scripts/gates/truth.py

check-warehouse: ## Snowflake's tables, columns, types and comments against the spec (G5)
	uv run python scripts/gates/warehouse.py schema

row-counts: ## Every table's row count against the phase spec's rules (G5)
	uv run python scripts/gates/warehouse.py counts

qa-p2: ## Write the G5 evidence in docs/phases/P2-qa from the warehouse
	uv run python scripts/qa/p2_qa.py

semantic-inputs: ## Introspect the warehouse and the dbt manifest into semantic/inputs (P3-T5)
	$(MAKE) -s dbt ARGS=parse
	uv run semantic-mcp introspect dbt
	uv run semantic-mcp introspect warehouse

semantic-build: ## Draft the semantic layer, apply corrections and certifications (P3-T5)
	uv run semantic-mcp build

semantic-live: ## Compile and run every metric of the layer on Snowflake (P3-T5)
	uv run semantic-mcp validate --live

certify: ## Itay only, in his own terminal: certify metrics of the layer [METRIC=id] (P3-T6)
	uv run semantic-mcp certify $(if $(METRIC),--metric $(METRIC))

# The Tableau sign-in keys live in the main checkout's .env, found through git so that a worktree
# reads the same file. Only the four TABLEAU_* keys are read from it, and never printed.
TABLEAU_WORKBOOK ?= Parcelo HR dashboards
TABLEAU_PROJECT ?= Parcelo HR
semantic-tableau: ## Check the workbook's views against the layer (P3-T9); stops since P6-T4 hid the views
	@PYTHONPATH=scripts uv run python -m tab.hidden
	@env_file="$$(dirname "$$(git rev-parse --path-format=absolute --git-common-dir)")/.env"; \
	PYTHONWARNINGS=ignore uv run semantic-mcp introspect tableau --workbook "$(TABLEAU_WORKBOOK)" \
		--project "$(TABLEAU_PROJECT)" --env-file "$$env_file" \
	&& uv run semantic-mcp build --check \
	&& PYTHONWARNINGS=ignore uv run semantic-mcp validate --tableau --env-file "$$env_file"

layer-facts: ## The 21 planted facts, compiled from the semantic layer (G6)
	uv run python scripts/gates/layer_facts.py

eval-questions: ## Every question's reference SQL against its recorded answer
	uv run python scripts/gates/eval_questions.py

BRANCH ?= dev
fresh-clone: ## Clone BRANCH (default dev), follow the README quickstart, get an answer (G7)
	uv run python scripts/gates/fresh_clone.py --branch $(BRANCH)

tableau-check: ## The published workbook and extract against tableau/workbook.yml, 14 checks (G8)
	PYTHONWARNINGS=ignore PYTHONPATH=scripts uv run python -m tab.check

tableau-parity: ## Every view's numbers against the reference SQL (G8); stops since P6-T4 hid the views
	PYTHONPATH=scripts uv run python -m tab.hidden
	PYTHONWARNINGS=ignore PYTHONPATH=scripts uv run python -m tab.parity

tableau-screenshots: ## Both dashboards as PNG images in tableau/screenshots
	PYTHONWARNINGS=ignore PYTHONPATH=scripts uv run python -m tab.screenshots

tableau-preview: ## Both dashboards' layout as SVG previews in tableau/layout (P4-T3)
	PYTHONWARNINGS=ignore PYTHONPATH=scripts uv run python -m tab.preview

tableau-build: ## Generate, validate and publish the data source and workbook (ADR-015; ARGS=--dry-run|--publish-source|--extract|--publish-workbook)
	PYTHONWARNINGS=ignore PYTHONPATH=scripts uv run python -m tab.build $(ARGS)

verify: ## All local checks, including Snowflake
	$(MAKE) -s lint test
	$(MAKE) -s dbt ARGS=test
	$(MAKE) -s check-warehouse
	$(MAKE) -s row-counts
	$(MAKE) -s truth
	$(MAKE) -s eval-questions
	$(MAKE) -s semantic-live
	$(MAKE) -s layer-facts
	$(MAKE) -s tableau-check

gate-p0: ## Gate G0 checks, writes docs/phases/P0-gate.md
	uv run python scripts/gates/gate_p0.py

gate-p1: ## Gates G1-G4 checks, writes docs/phases/P1-gate.md
	uv run python scripts/gates/gate_p1.py

gate-p2: ## Gate G5 checks, writes docs/phases/P2-gate.md
	uv run python scripts/gates/gate_p2.py

gate-p3: ## Gates G6-G7 checks, writes docs/phases/P3-gate.md
	uv run python scripts/gates/gate_p3.py

gate-p4: ## Gate G8 checks, writes docs/phases/P4-gate.md
	uv run python scripts/gates/gate_p4.py

gate-p5: ## Gates G9-G10 checks (as amended by ADR-016), writes docs/phases/P5-gate.md
	uv run python scripts/gates/gate_p5.py

gate-p6: ## Gate G11 checks, writes docs/phases/P6-gate.md
	uv run python scripts/gates/gate_p6.py

eval: ## One scored run through the agent (ADR-016): dev sets; ARGS=--holdout once; ARGS=--report
	uv run python scripts/evals/run_evals.py $(ARGS)
