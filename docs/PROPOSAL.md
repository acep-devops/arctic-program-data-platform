# ARCTIC Observable: Cloud Data Platform Proposal

## Executive Summary
This proposal outlines a phased modernization strategy for the ARCTIC project data infrastructure. We will transition legacy manual data processes (Airtable CSV exports, ad-hoc R scripts, and manual site updates) into an automated cloud data platform built on **Google Cloud Platform (BigQuery + Vertex AI)** and **Observable HQ**. 

The platform normalizes structured project tables and uses machine learning (ML) entity extraction on unstructured PDF reports—all managed via a local, version-controlled DataOps workflow in **Zed**.

---

## 1. Implementation Roadmap

To deliver rapid value while minimizing technical risk, work will be executed in two distinct phases:

### Phase 1: Proof of Concept (PoC) — *Current Scope*
* **Staging View Layer:** Deploy `stg_subtasks.sql` in BigQuery to resolve column spaces and date parsing for active subtasks.
* **Unstructured ML Extraction:** Execute Vertex AI `ML.GENERATE_TEXT` on 3–5 PDF program reports to extract structured JSON entities (organizations, locations, leads).
* **Observable Dashboard:** Connect the Gold analytics layer to Observable HQ via high-performance Apache Arrow streaming.
* **DataOps Repository:** Establish the `arctic-observable` GitHub repository for version-controlled SQL logic.

### Phase 2: Enterprise Scaling (Future Work)
* **Automated Ingestion:** Deploy Cloud Functions or Cloud Build triggers to auto-load Airtable CSV drops into GCS.
* **Historical Processing:** Run the complete historical archive of PDF reports through the Vertex AI extraction pipeline.
* **CI/CD Integration:** Set up GitHub Actions to validate and deploy BigQuery DDL scripts on pull request merges.

---

## 2. High-Level Data Architecture

```mermaid
flowchart TD
    subgraph Ingestion ["1. Bronze Layer (Raw)"]
        direction TB
        A1[Airtable CSV] -->|Upload| B1[GCS: acep-arctic-raw]
        B1 -->|Load Job| B2[(BigQuery: acep-arctic)]
        A2[PDF Reports] -->|Upload| B3[GCS: acep-arctic-raw/pdf-reports]
    end

    subgraph Transformation ["2. Silver Layer (Clean & ML)"]
        direction TB
        B2 -->|SQL Views| C1[(stg_subtasks)]
        B3 -->|Object Table| C2[External Metadata Table]
        C2 -->|Vertex AI Gemini| C3[(stg_pdf_entities)]
    end

    subgraph Analytics ["3. Gold Layer (Marts)"]
        direction TB
        C1 & C3 -->|SQL Join| D1[(gold_project_intelligence)]
    end

    subgraph Presentation ["4. Visualization Layer"]
        direction TB
        D1 -->|Apache Arrow| E1[Observable HQ Dashboard]
    end

    subgraph DataOps ["5. Local Workflow (Zed)"]
        direction TB
        G1[Claude Code CLI] -->|Managed Vertex API| G2[Local DDL SQL Files]
        G2 -->|Git Push| G3[GitHub: arctic-observable]
        G2 -->|bq query CLI| B2
    end

```

---

## 3. Key Benefits

1. **Zero Data Loss:** Raw Airtable data and PDF reports remain immutable in the Bronze layer; all cleaning occurs in dynamic SQL views.
2. **AI-Powered Entity Extraction:** Replaces manual data entry with automated extraction of researchers, organizations, and location coordinates directly from PDF reports.
3. **Institutional Privacy & Governance:** Prompts run through Vertex AI under our existing GCP enterprise agreement, ensuring prompts and document data are never used for external model training.
4. **Developer Efficiency:** All schema transformations (DDL SQL) are tracked in Git, ensuring 100% auditability and repeatability.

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
