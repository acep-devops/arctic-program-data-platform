# ARCTIC Program Data Platform (Proof of Concept) 

> Prototyping a BigQuery, Vertex AI, MCP, and Streamlit data platform for tracking Alaska Regional Collaboration for Technology Innovation and Commercialization (ARCTIC) activities, partners, locations, and research outputs.

> Supervised AI DataOps platform for modernizing legacy ARCTIC project data, utilizing native BigQuery ML Retrieval-Augmented Generation (RAG) connected to Vertex AI, Model Context Protocol (MCP) server integration, and interactive Streamlit dashboards on Google Cloud Platform.

---

```text
arctic-data-platform/
├── .agents/         # AI Dev Harness (build-time rules & specialized agents)
├── mcp_servers/     # AI Tool Bridge (safe, capped BQ vector search for agents)
├── pipelines/       # Core Data Platform (Medallion SQL — runs without AI)
├── scripts/         # Core GCP Setup & local hooks (runs without AI)
├── streamlit/       # Core UI, BI & FinOps dashboards (runs without AI)
└── Makefile         # Core Automation (runs without AI)

```

---

## 🏛️ Architecture Overview

The ARCTIC platform follows a disciplined Medallion DataOps architecture deployed to GCP project `acep-devops-2022`:

1. **Bronze Layer (Raw):** Airtable CSV exports and historical PDF reports are pre-loaded in Google Cloud Storage (`gs://acep-arctic-raw/`) and mapped directly into BigQuery (`raw_subtasks` and `raw_pdf_reports` Object Table). In accordance with PoC standards, **no external API extraction scripts are built in `src/**`.
2. **Silver Layer (Clean & AI RAG):** All SQL transformations live strictly under `pipelines/` (never `models/`). Standardized Airtable project records are defined in `pipelines/silver/stg_airtable_projects.sql`. Unstructured PDF semantics are handled via **native BigQuery ML RAG** (`AI.GENERATE_EMBEDDING` and `VECTOR_SEARCH`) connected to Vertex AI (`text-embedding-005`).
3. **Gold Layer (Analytics Marts):** Business joins and project intelligence are materialized via `pipelines/gold/gold_project_intelligence.sql`.
4. **Presentation Layer:** The interactive DataOps and BI dashboard entry point is strictly located at `streamlit/app.py`.
5. **Reproducible Provisioning (Phase 1 CLI):** Pre-existing GCS and BigQuery resources are wired to Vertex AI via an idempotent bash script (`scripts/setup_gcp.sh`). Full Infrastructure as Code (OpenTofu) is deferred to Phase 2 multi-environment scaling.
6. **AI Agent Tooling:** Model Context Protocol (MCP) servers expose parameterized, byte-capped BigQuery vector searches to local Antigravity (`agy`) agents operating in a secure terminal sandbox.

---

## 🤖 Why Agents + MCP (vs. Manual SQL Alone)

The core platform (`pipelines/`, `scripts/`, `streamlit/`) runs 100% independently on standard GCP and BigQuery—if `.agents/` and `mcp_servers/` were deleted tomorrow, production would not break. Adding the AI harness gives engineers and analysts two distinct advantages:

| Workflow | Manual BigQuery SQL Only | With Agents (`.agents/`) + MCP (`mcp_servers/`) |
| --- | --- | --- |
| **Pipeline Development** | Manually inspect messy schemas, write SQL, check naming conventions, and run dry-runs. | **Agents** draft Silver/Gold SQL faster while automatically enforcing repo rules (`lower_snake_case`, `SAFE_CAST`, `text-embedding-005`, dry-run gates). |
| **Security & Cost Guardrails** | Rely on manual code review to catch missing scan caps or leaked credentials. | **`security-reviewer`** audits IAM bindings and query caps; `make verify` enforces `gitleaks` and `.gitignore` rules before every push. |
| **Data Exploration (RAG)** | Users are limited to pre-built charts and static filters in Streamlit. | **MCP** exposes locked-down, parameterized `VECTOR_SEARCH` behind a hard **100 MB** scan cap—letting AI answer ad-hoc research questions over ACEP PDFs without SQL hallucination. |

---

## 📚 Project Documentation

* **[PROPOSAL.md](https://www.google.com/search?q=./docs/PROPOSAL.md)** — Executive summary, Phase 1 PoC scope, and managerial implementation roadmap.
* **[Technical Architecture Specification](https://www.google.com/search?q=./docs/architecture_spec.md)** — GCS bucket paths, BigQuery dataset specs, Medallion layer mappings, and repository structure.
* **[Data Governance & Cost Analysis](https://www.google.com/search?q=./docs/governance_and_cost.md)** — University of Alaska GCP privacy compliance, Vertex AI pricing breakdowns, and billing guardrails.

---

## ⚙️ Local Development Setup

### Prerequisites

* **Python 3.11+**: Managed locally via `.venv` (`make setup`).
* **GCP CLI (`gcloud` & `bq`)**: Installed and configured locally.
* **Code Editor**: Zed (or VS Code) with integrated terminal.
* **Antigravity CLI (`agy`)**: Installed for local DataOps, AI orchestration, and MCP server management.
* **GCP Project Access**: `acep-devops-2022` with BigQuery Data Editor and Vertex AI User permissions.

### 1. Bootstrap Local Environment

```bash
make setup

```

### 2. Authenticate Local Environment

```bash
make auth

```

*(Runs `gcloud auth application-default login` and sets quota project `acep-devops-2022`.)*

### 3. Configure BigQuery ↔ Vertex AI Connection

Run once to create `acep-devops-2022.US.vertex_ai_conn` and grant least-privilege IAM roles ($0.00 cost):

```bash
make setup-gcp

```

### 4. Antigravity CLI (`agy`) & Sandboxing

See: [`docs/dev_notes/antigravity_cli_setup.md`](https://www.google.com/search?q=./docs/dev_notes/antigravity_cli_setup.md)

Restrict the `agy` agent to execute commands only within the project directory:

```bash
agy config set enableTerminalSandbox true

```

---

## 🚀 Execution & Verification

### Run Local Verification Suite

Checks `.venv`, `gitleaks` secret scanning, `pytest`, BigQuery SQL dry-runs, and `.gitignore` completeness:

```bash
make verify

```

### Dry-Run a Single SQL File

```bash
bq query --use_legacy_sql=false --dry_run < pipelines/silver/stg_airtable_projects.sql

```

### Deploy a Single View

```bash
bq query --use_legacy_sql=false < pipelines/silver/stg_airtable_projects.sql

```

### Launch Streamlit Dashboard

```bash
make dashboard

```
