# ARCTIC Data Platform: Cloud Data & AI Proposal

## Executive Summary
This proposal outlines a phased modernization strategy for the ARCTIC project data infrastructure. We will transition legacy manual data processes into an automated, supervised cloud data platform built on **Google Cloud Platform (BigQuery + Vertex AI)** and **Streamlit**. 

Raw project data (Airtable CSV exports and historical PDF reports) has already been landed into **Google Cloud Storage (`gs://acep-arctic-raw/`)** and BigQuery tables as the immutable Bronze layer, eliminating the need to construct brittle API extraction scripts in `src/`.

The platform normalizes structured project tables in `pipelines/silver/stg_airtable_projects.sql` and utilizes **BigQuery ML native RAG** (via BigQuery Cloud Resource connections to Vertex AI using `AI.GENERATE_EMBEDDING` and `VECTOR_SEARCH`). Model Context Protocol (MCP) servers expose these capabilities directly to local AI agents. All orchestration is managed via a version-controlled DataOps workflow using the **Antigravity CLI (`agy`)** in **Zed**.

---

## 1. Implementation Roadmap

To deliver rapid value while minimizing technical risk, work is executed in two distinct phases:

### Phase 1: Proof of Concept (PoC) — *Current Scope*
- **Bronze Layer Direct Ingestion:** Leverage pre-existing Airtable CSV dumps (`raw_subtasks`) and historical PDF reports (`raw_pdf_reports` Object Table) directly in BigQuery. No custom ingestion scripts in `src/`.
- **Staging View Layer:** Deploy `pipelines/silver/stg_airtable_projects.sql` in BigQuery to standardize column names to `snake_case` and cast dates.
- **Native BigQuery RAG & ML (Vertex AI):** Establish a BigQuery Cloud Resource connection to Vertex AI. Generate text embeddings directly in BigQuery with `AI.GENERATE_EMBEDDING` and execute semantic queries via `VECTOR_SEARCH` across PDF extracts.
- **MCP Server Integration:** Expose BigQuery SQL queries and vector search tools to the `agy` agent using an isolated BigQuery MCP server.
- **Streamlit Dashboard:** Deploy `streamlit/app.py` querying Gold analytics (`gold_project_intelligence`) and Cloud Logging AI telemetry to visualize project deliverables and AI token burn simultaneously.
- **Infrastructure as Code (IaC):** Terraform & Terragrunt in `infra/` strictly own all BigQuery datasets, GCS buckets, and Vertex AI connections. Use Terraform `import` blocks to adopt pre-existing GCP resources safely without data loss.

### Phase 2: Enterprise Scaling (Future Work)
- **Automated Event-Driven Ingestion:** Deploy Cloud Storage notification triggers or Cloud Functions to auto-load recurring Airtable CSV drops into GCS.
- **Enterprise-Wide RAG Knowledge Base:** Index the entire 60-year historical archive of PDF reports through BigQuery ML `VECTOR_SEARCH` for cross-project research synthesis.
- **CI/CD Integration:** Set up GitHub Actions to validate SQL syntax (`bq query --dry_run`) and deploy BigQuery DDL scripts on pull request merges.

---

## 2. High-Level Data Architecture
```mermaid
flowchart TD
    subgraph Ingestion ["1. Bronze Layer (Raw - Pre-Loaded GCS & BigQuery)"]
        direction TB
        A1[Existing Airtable CSVs] -->|Direct Ingestion| B1[gs://acep-arctic-raw/airtable/]
        B1 --> B2[(BigQuery Bronze: raw_subtasks)]
        A2[Existing PDF Reports] -->|Direct Storage| B3[gs://acep-arctic-raw/pdf-reports/]
        B3 --> B4[(BigQuery Object Table: raw_pdf_reports)]
    end

    subgraph Transformation ["2. Silver Layer (Clean & BigQuery Native RAG)"]
        direction TB
        B2 -->|pipelines/silver/| C1[(stg_airtable_projects)]
        B4 -->|BQ Connection: vertex_ai_conn| C2[Vertex AI Remote Model: text-embedding-005]
        C2 -->|AI.GENERATE_EMBEDDING| C3[(stg_pdf_embeddings)]
        C3 -->|VECTOR_SEARCH| C4[(stg_pdf_entities)]
    end

    subgraph Analytics ["3. Gold Layer (Marts)"]
        direction TB
        C1 & C4 -->|pipelines/gold/ SQL Join| D1[(gold_project_intelligence)]
    end

    subgraph Governance ["4. FinOps & Telemetry Datasets (acep-devops-2022)"]
        direction TB
        F1[Cloud Billing Export] --> F2[(billing_export.gcp_billing_export_resource_v1_*)]
        F3[BigQuery Jobs Metadata] --> F4[(INFORMATION_SCHEMA.JOBS_BY_PROJECT)]
        G3[Cloud Logging Sink / Local SQLite] --> F5[(telemetry.ai_telemetry_logs)]
    end

    subgraph Presentation ["5. Visualization Layer (streamlit/app.py Router)"]
        direction TB
        D1 -->|BigQuery Python Client| E1[pages/arctic_data.py: Project Intelligence]
        F5 -->|BigQuery / SQLite| E2[pages/ai_telemetry.py: AI & Agent Telemetry]
        F2 & F4 -->|BigQuery Python Client| E3[pages/finops.py: GCP FinOps]
    end

    subgraph DataOps ["6. Local Workflow, IAM & IaC"]
        direction TB
        G1[Antigravity CLI: agy] -->|BigQuery MCP Server| C4
        G1 -->|Pre/Post Hooks| G3
        G2[Terraform / Terragrunt: infra/] -->|Owns & Imports Datasets/Buckets| B1 & B2 & F2 & F5
        G2 -->|Grants roles/aiplatform.user| C2
    end
```



---

## 3. Key Architectural Benefits

1. **Native BigQuery RAG (No Data Egress):** Embedding generation (`AI.GENERATE_EMBEDDING`) and vector search (`VECTOR_SEARCH`) occur entirely inside BigQuery via Vertex AI remote connections, eliminating external vector database subscription costs and security risks.
2. **Zero Code Duplication for Ingestion:** By acknowledging that raw Airtable CSVs and PDF archives already exist in GCS and BigQuery, we avoid writing custom API extraction code in `src/`.
3. **Unified Data & AI Observability:** Streamlit (`streamlit/app.py`) provides single-pane-of-glass visibility into both project deliverables and AI operational telemetry (token spend, latency, and tool invocations).
4. **Strict Infrastructure as Code:** Terraform/Terragrunt manages all datasets, buckets, and ML connections with `import` safeguards for pre-existing GCP resources.
5. **Institutional Privacy & Governance:** Prompts and embeddings execute under the University of Alaska GCP enterprise agreement with zero model training and terminal-sandboxed `agy` local agents.
