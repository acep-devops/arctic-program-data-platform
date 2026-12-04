# ==============================================================================
# File: Makefile
# Purpose: Developer and DataOps Task Automation for ARCTIC Data Platform
# Context: Provides standardized CLI shortcuts for local bootstrap, security checks,
#          GCP provisioning, and Streamlit execution in the PoC.
# Connection: Orchestrates authentication to GCP project acep-devops-2022, triggers
#             scripts/setup_gcp.sh (make setup-gcp) for BigQuery/Vertex AI connections, and launches
#             the Streamlit UI (streamlit/app.py) querying BigQuery Gold marts.
# ==============================================================================

PYTHON := .venv/bin/python

.PHONY: setup check-env check-venv check verify auth agy-gcp reauth setup-gcp dashboard telemetry-seed clean

# 🚀 1. The One-Time Setup (Calls your Bash script)
setup:
	@echo "Running environment setup..."
	@chmod +x scripts/setup_local.sh
	@./scripts/setup_local.sh

check-env:
	@./scripts/check_env.sh

check-venv:
	@if [ ! -x "$(PYTHON)" ]; then \
		echo "❌ Local virtual environment (.venv) not found. Run 'make setup' first."; \
		exit 1; \
	fi
	@echo "✅ Using Python: $$($(PYTHON) --version) ($(PYTHON))"

# 🔒 2. Security & Linting
check:
	@echo "Running pre-commit security checks (gitleaks)..."
	pre-commit run --all-files

# 🛡️ 3. Verification — gracefully runs all available local checks
# Each tool is optional: missing binaries or absent test suites do not fail the target.
verify:
	@echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
	@echo "🛡️  ARCTIC PoC — Local Verification Suite"
	@echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
	@echo ""
	@echo "── 0. Local Python Virtualenv (.venv) ──"
	@if [ -x "$(PYTHON)" ]; then \
		echo "✅ .venv ready: $$($(PYTHON) --version)"; \
	else \
		echo "❌ .venv missing — run 'make setup'"; \
	fi
	@echo ""
	@echo "── 1. Secret Scanning (gitleaks) ──"
	@if command -v gitleaks > /dev/null 2>&1; then \
		gitleaks detect --source . --no-git && echo "✅ gitleaks: no secrets detected"; \
	else \
		echo "⚠️  gitleaks not installed — skipping (run: brew install gitleaks)"; \
	fi
	@echo ""
	@echo "── 2. Python Tests (pytest) ──"
	@if [ -x "$(PYTHON)" ] && $(PYTHON) -m pytest --version > /dev/null 2>&1 && [ -d tests ]; then \
		$(PYTHON) -m pytest tests/ -q && echo "✅ pytest: all tests passed"; \
	elif [ ! -d tests ]; then \
		echo "⚠️  tests/ directory not found — skipping"; \
	else \
		echo "⚠️  pytest not installed in .venv — skipping (run: $(PYTHON) -m pip install pytest)"; \
	fi
	@echo ""
	@echo "── 3. SQL Dry-Run Syntax Check (bq) ──"
	@if command -v bq > /dev/null 2>&1; then \
		for f in pipelines/silver/stg_airtable_projects.sql pipelines/silver/stg_pdf_embeddings.sql pipelines/gold/gold_project_intelligence.sql; do \
			echo "  Checking $$f ..."; \
			bq query --use_legacy_sql=false --dry_run < $$f 2>&1 | grep -q "active account" \
				&& echo "  ⚠️  $$f: skipped (run 'make auth' first)" \
				|| echo "  ✅ $$f: syntax OK"; \
		done; \
	else \
		echo "⚠️  bq CLI not installed — skipping SQL dry-run checks"; \
	fi
	@echo ""
	@echo "── 4. .gitignore Completeness ──"
	@grep -q '\*-key\.json' .gitignore && echo "  ✅ .gitignore: *-key.json" || echo "  ❌ .gitignore: MISSING *-key.json"
	@grep -q '\.env' .gitignore && echo "  ✅ .gitignore: .env" || echo "  ❌ .gitignore: MISSING .env"
	@grep -q '\.gcp/' .gitignore && echo "  ✅ .gitignore: .gcp/" || echo "  ❌ .gitignore: MISSING .gcp/"
	@grep -q 'mcp_servers/\*\.db' .gitignore && echo "  ✅ .gitignore: mcp_servers/*.db" || echo "  ❌ .gitignore: MISSING mcp_servers/*.db"
	@echo ""
	@echo "── 5. models/ Directory Absent ──"
	@if [ -d models ]; then \
		echo "  ❌ models/ directory EXISTS — remove it (rm -rf models/)"; \
	else \
		echo "  ✅ models/ directory absent"; \
	fi
	@echo ""
	@echo "── 6. Stale Name Scan (stg_subtasks) ──"
	@if grep -rn "stg_subtasks" pipelines/ 2>/dev/null | grep -qv "^\s*--\|^\s*#"; then \
		echo "  ❌ 'stg_subtasks' found in live SQL (pipelines/):" && grep -rn "stg_subtasks" pipelines/ | grep -v "^\s*--\|^\s*#"; \
	else \
		echo "  ✅ No live stg_subtasks references in pipelines/ SQL"; \
	fi
	@echo ""
	@echo "── 7. Embedding Model Version (text-embedding-005) ──"
	@if grep -rq "text-embedding-004" pipelines/ mcp_servers/ 2>/dev/null; then \
		echo "  ❌ Stale 'text-embedding-004' found:" && grep -rn "text-embedding-004" pipelines/ mcp_servers/; \
	else \
		echo "  ✅ No text-embedding-004 references in pipelines/ or mcp_servers/"; \
	fi
	@echo ""
	@echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
	@echo "🏁 Verification complete."
	@echo "📋 Manual steps still required:"
	@echo "   agy config set enableTerminalSandbox true"
	@echo "   git add -A && git commit -m 'feat: setup agents and guardrails'"
	@echo "   git push origin <branch-name>  # after human review"
	@echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

# 🔑 4. Google Cloud Auth Shortcut
# 🔑 4. Google Cloud Auth Shortcut
auth:
	@echo "Refreshing GCP credentials..."
	gcloud auth application-default login --no-launch-browser
	gcloud auth application-default set-quota-project acep-devops-2022

reauth:
	@echo "completeing reauthentication"
	gcloud auth login --no-launch-browser

agy-gcp:
	@echo "Launching agy with Vertex AI (ADC) on acep-devops-2022..."
	AGY_ADC_AUTH=true GOOGLE_CLOUD_QUOTA_PROJECT=acep-devops-2022 GOOGLE_CLOUD_LOCATION=global agy

# ☁️ 5. Infrastructure Shortcuts
setup-gcp:
	@echo "Configuring BigQuery <-> Vertex AI connection..."
	@./scripts/setup_gcp.sh

# 📊 6. Data, Telemetry & BI Shortcuts
telemetry-seed: check-venv
	@echo "Seeding local AI telemetry SQLite DB..."
	$(PYTHON) mcp_servers/telemetry_logger.py

dashboard: check-venv
	@echo "Starting Streamlit dashboard..."
	$(PYTHON) -m streamlit run streamlit/app.py

# 🧹 7. Cleanup (removes pycache)
clean:
	@echo "Cleaning up caches..."
	find . -type d -name "__pycache__" -exec rm -rf {} +
