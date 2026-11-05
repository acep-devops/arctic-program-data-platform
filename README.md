# ARCTIC Observable

> Supervised AI DataOps repository for standardizing legacy ARCTIC project data and performing unstructured PDF entity extraction in Google Cloud Platform (BigQuery + Vertex AI), serving interactive dashboards.

---

## 📚 Project Documentation

* **[PROPOSAL.md](./docs/PROPOSAL.md)** — Executive summary, Phase 1 PoC scope, and managerial implementation roadmap.
* **[Technical Architecture Specification](./docs/architecture_spec.md)** — GCS bucket paths, BigQuery dataset specs, Medallion layer mappings, and repository structure.
* **[Data Governance & Cost Analysis](./docs/governance_and_cost.md)** — University of Alaska GCP privacy compliance, Vertex AI pricing breakdowns, and billing guardrails.

---

## 📁 Repository Structure Plan

```text
arctic-observable/
├── README.md                          # Project landing page & quickstart
├── PROPOSAL.md                        # Managerial pitch & rollout strategy
├── docs/
│   ├── architecture_spec.md           # Technical blueprint & schema definitions
│   └── governance_and_cost.md         # Compliance & budget guardrails
├── models/
│   ├── 01_bronze_raw/                 # Schema notes for raw Airtable & GCS uploads
│   ├── 02_silver_staging/             # SQL views for data cleaning & ML entity tables
│   │   ├── stg_subtasks.sql
│   │   └── stg_pdf_entities.sql
│   └── 03_gold_marts/                 # Joined analytics views for Observable HQ
│       └── gold_project_intelligence.sql
├── prompts/                           # LLM prompt templates & engineering logs
│   └── pdf_ner_prompt.md
└── scripts/                           # CLI automation deployment tools
    └── deploy_views.sh

```

---

## ⚙️ Local Development Setup
#TODO (update)
### Prerequisites

* **GCP CLI (`gcloud`)**: Installed and configured locally.
* **Code Editor**: Zed (or VS Code) with integrated terminal.
* **GCP Project Access**: `acep-devops-2022` with BigQuery Data Editor permissions.

### 1. Authenticate Local Environment

```bash
gcloud auth login
gcloud auth application-default login
gcloud config set project acep-devops-2022

```

### 2. Configure Claude Code via Vertex AI

Set the local environment variables in your terminal profile (`~/.zshrc` or `~/.bashrc`):

```bash
export CLAUDE_CODE_USE_VERTEX=1
export ANTHROPIC_VERTEX_PROJECT_ID="acep-devops-2022"
export CLOUD_ML_REGION="global"

```

---

## 🚀 Execution & Deployment

### Dry-Run SQL Syntax & Cost Check

Validate query logic and byte scan costs without executing or modifying database state:

```bash
bq query --use_legacy_sql=false --dry_run < models/02_silver_staging/stg_subtasks.sql

```

### Deploy a Single View

```bash
bq query --use_legacy_sql=false < models/02_silver_staging/stg_subtasks.sql

```

### Execute Complete Pipeline Deployment

Rebuild all Silver staging views and Gold analytical marts in sequence:

```bash
./scripts/deploy_views.sh

```
