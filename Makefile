# Every target that isn't built yet fails on purpose and names the phase that builds it.
# Replace a target's recipe in the PR that builds it.
SHELL := /bin/bash

define pending
	@echo "Not built yet: arrives in $(1). See docs/phases/." >&2; exit 1
endef

.PHONY: help hooks check-tracked doctor lint test sf-ping sf-probe sf-probe-tableau scan-identifiers erd verify gate-p0 gate-p1 gate-p2 gate-p3 gate-p4 gate-p5 gate-p6 eval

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

scan-identifiers: ## Fail if a Snowflake account identifier appears anywhere public
	uv run python scripts/gates/scan_identifiers.py

erd: ## Write docs/erd.md from spec/schema.yml
	uv run python -m hr_datagen.erd

verify: ## All local checks, including Snowflake
	$(call pending,P2)

gate-p0: ## Gate G0 checks, writes docs/phases/P0-gate.md
	uv run python scripts/gates/gate_p0.py

gate-p1: ## Gates G1-G4 checks, writes docs/phases/P1-gate.md
	uv run python scripts/gates/gate_p1.py

gate-p2: ## Gate G5 checks
	$(call pending,P2)

gate-p3: ## Gates G6-G7 checks
	$(call pending,P3)

gate-p4: ## Gate G8 checks
	$(call pending,P4)

gate-p5: ## Gates G9-G10 checks
	$(call pending,P5)

gate-p6: ## Gate G11 checks
	$(call pending,P6)

eval: ## Run every eval and write a dated report
	$(call pending,P5)
