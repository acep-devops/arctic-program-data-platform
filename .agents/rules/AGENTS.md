
# ARCTIC Data Platform — Shared Agent Rules

> This file is the **single source of truth** for all AI agents operating in this repository.
> Every agent must read and comply with these constants and rules before taking any action.

---

## Project Constants

| Constant | Value |
|---|---|
| **GCP Project** | `acep-devops-2022` |
| **BigQuery Dataset** | `acep-arctic` |
| **GCS Raw Bucket** | `gs://acep-arctic-raw/` |
| **BQ Vertex AI Connection** | `acep-devops-2022.US.vertex_ai_conn` |
| **Embedding Model** | `text-embedding-005` |
| **Streamlit Entry Point** | `streamlit/app.py` |
| **Provisioning Script** | `scripts/setup_gcp.sh` (Phase 1 CLI; OpenTofu deferred to Phase 2) |

---

## Rule 1 — Medallion SQL: `pipelines/` Only

- All SQL transformations, DDL, and BigQuery views must reside in `pipelines/`.
- Sub-directories are strictly: `pipelines/bronze/`, `pipelines/silver/`, `pipelines/gold/`.
- **`models/` is permanently banned.** It is a deprecated dbt convention. Never create or reference it.

## Rule 2 — Silver Table Name: `stg_airtable_projects`

- The canonical Silver view for Airtable project data is `stg_airtable_projects`.
- Defined in `pipelines/silver/stg_airtable_projects.sql`.
- **`stg_subtasks` must never be used or referenced.** It is a retired alias.
- All column names must follow `lower_snake_case`. Dates must use `SAFE_CAST(col AS DATE)`.

## Rule 3 — Embedding Model: `text-embedding-005`

- All Vertex AI embedding operations must reference **`text-embedding-005`** (not `004` or any older version).
- The BigQuery remote model is defined as:
  ```sql
  CREATE OR REPLACE MODEL `acep-devops-2022.acep-arctic.vertex_text_embedding_model`
  REMOTE WITH CONNECTION `acep-devops-2022.US.vertex_ai_conn`
  OPTIONS (ENDPOINT = 'text-embedding-005');

```

* Use `ML.GENERATE_EMBEDDING` or `AI.GENERATE_EMBEDDING` exclusively. No external embedding APIs.

## Rule 4 — Native BigQuery RAG (No External Vector Databases)

* Retrieval-Augmented Generation (RAG) must run entirely inside BigQuery using `VECTOR_SEARCH` and Vertex AI remote connections.
* **External vector databases (Pinecone, Chroma, Weaviate, Milvus, etc.) are prohibited.**
* MCP servers (`mcp_servers/pdf_extractor/server.py`) expose BigQuery SQL and vector search tools to agents using `FastMCP`.
* Every BigQuery query job must set `maximum_bytes_billed` to cap accidental spend.

## Rule 5 — Bronze Layer: Pre-Loaded (No `src/` API Scrapers)

* Raw Airtable CSVs and PDF reports already exist in GCS and BigQuery as the Bronze layer.
* **Do not build or maintain external API ingestion scripts in `src/`.** The directory does not exist.
* Bronze tables: `raw_subtasks` (native table), `raw_pdf_reports` (BigQuery Object Table over GCS).

## Rule 6 — Streamlit Entry Point: `streamlit/app.py`

* The dashboard is exclusively `streamlit/app.py`. No other dashboard entry points exist.
* **`scripts/dashboard.py` must never be created or referenced.**

## Rule 7 — Idempotent CLI Provisioning (`scripts/setup_gcp.sh`)

* For Phase 1 PoC, GCS buckets and BigQuery datasets are pre-existing; the Vertex AI connection and its IAM bindings are managed solely via `scripts/setup_gcp.sh` (`make setup-gcp`).
* **Do not create an `infra/` or Terraform/OpenTofu directory in Phase 1** (IaC is scoped for Phase 2 multi-environment promotion).
* Never grant broad project-wide storage roles; scope GCS access strictly to `gs://acep-arctic-raw` with `roles/storage.objectViewer`.

## Rule 8 — Query Safety: Always Dry-Run First

* Before executing any DDL or DML against BigQuery, run:
```bash
bq query --use_legacy_sql=false --dry_run < pipelines/silver/stg_airtable_projects.sql

```


* The free monthly analysis tier is 1 TiB. Stay within it.

## Rule 9 — Security-Reviewer is Read-Only

* The `security-reviewer` agent operates in **audit-only mode**.
* It must **not** write files, execute shell commands, or modify infrastructure.
* It reads code, IAM configs, `.gitignore`, and pipeline SQL to report gaps only.
* It may recommend actions; a human or another agent must execute them.

## Rule 10 — Human Owns `git push` and Merges

* Agents may draft and edit files, run dry-run checks, and open PRs on feature branches.
* **No agent shall `git push` to `main` or any protected branch.**
* See `docs/dev_notes/ai_rules.md` for the full AI + Git workflow policy.

---

## Agent Roster

| Agent File | Role | Write Access |
| --- | --- | --- |
| `.agents/agents/analytics-engineer.md` | SQL pipelines, BigQuery ML RAG | ✅ `pipelines/` |
| `.agents/agents/dataops-engineer.md` | Orchestration, MCP servers, telemetry, `scripts/` | ✅ `pipelines/`, `mcp_servers/`, `scripts/` |
| `.agents/agents/security-reviewer.md` | Audit only — secrets, IAM, cost | 🚫 Read-only |
