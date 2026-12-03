# ARCTIC Data Platform — System Architecture (`acep-devops-2022`)

Idempotent CLI provisioning, medallion BigQuery pipelines, Vertex AI embeddings, and multi-page Streamlit observability for the ARCTIC Proof of Concept.

## 1. High-Level Data & Observability Flow

```mermaid
flowchart LR
    subgraph Raw["1. Raw Storage (GCS / BQ)"]
        A[Airtable CSVs & PDFs]
    end

    subgraph Transform["2. BigQuery + Vertex AI"]
        B[Silver Cleaning & Embeddings]
        C[(Gold Project Mart)]
        B --> C
    end

    subgraph Ops["3. FinOps & Logs"]
        D[(Billing & AI Telemetry)]
    end

    subgraph UI["4. Streamlit App"]
        E[BI, AI Telemetry & FinOps Pages]
    end

    A --> B
    C --> E
    D --> E

```

---

## 2. Cloud Storage & BigQuery Datasets

| Layer / Domain | Resource Identifier | Purpose | Provisioning / Status |
| --- | --- | --- | --- |
| **Bronze (Raw)** | `gs://acep-arctic-raw/` | Source Airtable CSVs and ACEP research PDFs | Pre-existing (GCP Console) |
| **Bronze / Silver / Gold** | `acep-devops-2022.acep-arctic` | Raw tables (`raw_subtasks`, `raw_pdf_reports`), Silver staging (`stg_airtable_projects`, `stg_pdf_embeddings`), and Gold mart (`gold_project_intelligence`) | Pre-existing (SQL views in `pipelines/`) |
| **FinOps** | `acep-devops-2022.billing_export` | Official GCP Cloud Billing export (`gcp_billing_export_resource_v1_*`) | Pre-existing (GCP Billing Export) |
| **AI Telemetry** | `telemetry.db` / `acep-devops-2022.telemetry` | Vertex AI & Antigravity (`agy`) execution logs (`agy_events` / `ai_telemetry_logs`) | Local SQLite (`scripts/agy_telemetry_hook.py`) |

---

## 3. IAM & Security Boundaries

| Identity / Principal | Bound Resource | IAM Role | Purpose |
| --- | --- | --- | --- |
| **BQ Remote Connection (`vertex-ai-conn`)** | Project `acep-devops-2022` | `roles/aiplatform.user` | Allows BigQuery `AI.GENERATE_EMBEDDING` to call `text-embedding-005` (wired via `scripts/setup_gcp.sh`) |
| **BQ Remote Connection (`vertex-ai-conn`)** | Bucket `gs://acep-arctic-raw` | `roles/storage.objectViewer` | Allows BigQuery Object Table (`raw_pdf_reports`) read-only access to PDFs without data egress |
| **Local Developer / CLI (`gcloud` ADC)** | Project `acep-devops-2022` | Least-privilege project roles | Runs `make setup-gcp`, `make dashboard`, and `bq` dry-runs |
| **Agent Guardrails (`security-reviewer`)** | Local Git Repo | Read-only audit | Enforces `gitleaks`, `.gitignore` rules, and SQL dry-run checks |

---

## 4. Streamlit Application Routing (`streamlit/app.py`)

| Sidebar Section | Route File | Primary Data Sources | Key Views (`st.tabs`) |
| --- | --- | --- | --- |
| **DataOps & Observability** | `streamlit/pages/finops.py` | `billing_export`, `region-us.INFORMATION_SCHEMA.JOBS_BY_PROJECT` | Actual Spend (MTD), Service & SKU Breakdown, BQ Bytes Billed |
| **DataOps & Observability** | `streamlit/pages/ai_telemetry.py` | Local `telemetry.db` (or `telemetry.ai_telemetry_logs`) | Token & Cost Burn, Latency & Errors, Prompt & Tool Traces |
| **ARCTIC Gold Marts** | `streamlit/pages/arctic_data.py` | `gold.gold_project_intelligence` | Executive Summary, Project Explorer |

```

