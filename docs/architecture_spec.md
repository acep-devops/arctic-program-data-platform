# ARCTIC Observable: Technical Architecture Specification

## 1. Storage & Database Specifications

### Cloud Storage (GCS) Landing Zone

* **Bucket Name:** `gs://acep-arctic-raw/`
* **Raw CSV Path:** `gs://acep-arctic-raw/airtable/`
* **Raw PDF Path:** `gs://acep-arctic-raw/pdf-reports/`

### BigQuery Dataset Structure

* **GCP Project:** `acep-devops-2022`
* **Dataset:** `acep-arctic`

---

## 2. Medallion Data Architecture Layering

| Layer | Object Name | Storage Type | Logic / Description |
| --- | --- | --- | --- |
| **Bronze** | `raw_subtasks` | Native Table | Direct append from Airtable CSV uploads. |
| **Bronze** | `raw_pdf_reports` | Object Table | External table pointing to `gs://acep-arctic-raw/pdf-reports/*.pdf`. |
| **Silver** | `stg_subtasks` | SQL View | Standardizes headers to `snake_case`, parses dates using `SAFE_CAST(col AS DATE)`. |
| **Silver** | `stg_pdf_entities` | Native Table | Extracted structured JSON entities generated via Vertex AI over `raw_pdf_reports`. |
| **Gold** | `gold_project_intelligence` | SQL View | Inner join between `stg_subtasks` and `stg_pdf_entities` for dashboard consumption. |

---

## 3. Repository Structure & Tooling

```text
arctic-observable/
├── README.md                          # Repository landing page
├── PROPOSAL.md                        # Managerial proposal & rollout plan
├── docs/
│   └── architecture_spec.md           # This technical specification
├── models/
│   ├── 01_bronze_raw/                 # Raw schema notes & metadata
│   ├── 02_silver_staging/             # Cleaning & ML DDL scripts
│   │   ├── stg_subtasks.sql
│   │   └── stg_pdf_entities.sql
│   └── 03_gold_marts/                 # Final Observable view definitions
│       └── gold_project_intelligence.sql
├── prompts/                           # LLM prompt templates
│   └── pdf_ner_prompt.md
└── scripts/                           # Local CLI deployment tools
    └── deploy_views.sh

```

### DataOps Workflows (Zed Terminal)

* **Authentication:** `gcloud auth application-default login`
* **Claude Code via Vertex:** `export CLAUDE_CODE_USE_VERTEX=1`
* **Deploying DDL:** `bq query --use_legacy_sql=false < models/02_silver_staging/stg_subtasks.sql`
