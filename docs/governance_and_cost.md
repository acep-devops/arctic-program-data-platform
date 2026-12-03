# University of Alaska: Data Governance & Cost Analysis

This document details the data privacy compliance, real GCP/Vertex AI cost structure, and automated financial and security guardrails for deploying the **University-provided Antigravity (`agy`) CLI** alongside **Streamlit**, **BigQuery ML**, and **Vertex AI** within the University of Alaska (UA) GCP environment (`acep-devops-2022`).

---

## 1. Data Privacy, MCP Sandboxing, & Enterprise Compliance

Utilizing the university's enterprise-licensed Antigravity (`agy`) CLI alongside keyless GCP infrastructure complies with UA's data governance requirements:

* **University Enterprise License:** AI orchestration and coding assistance are handled via the university's `agy` tier. All prompt inputs, retrieved RAG context, and extracted datasets are covered by institutional privacy agreements and protected from public API data harvesting.
* **Zero Model Training Policy:** The enterprise agreement legally prohibits using university data (prompts, completions, or local RAG context) to train foundation models.
* **Local Agent Sandboxing:** The `agy` CLI enforces a strict workspace sandbox (`enableTerminalSandbox`). The agent cannot execute tools, read files via MCP, or perform DDL modifications outside the `arctic-observable` repository scope.
* **Keyless BigQuery ML & Vertex AI Security:** Provisioned via `make setup-gcp` (`scripts/setup_gcp.sh`), Retrieval-Augmented Generation (RAG) executes natively inside BigQuery using a Google Cloud Resource connection (`acep-devops-2022.US.vertex_ai_conn`) with least-privilege IAM (`roles/aiplatform.user` and bucket-scoped `roles/storage.objectViewer` on `gs://acep-arctic-raw`). Zero downloadable JSON service account keys are created, and zero data leaves the GCP boundary during embedding generation or vector search.
* **Local Telemetry Privacy:** Agent tool-call and latency telemetry (`scripts/agy_telemetry_hook.py`) is stored strictly in a local, git-ignored SQLite database (`telemetry.db`) and never transmitted to external analytics services.
* **GCP Infrastructure Security:** Underlying storage and compute layers (BigQuery, Vertex AI, and Cloud Storage) operate strictly within the GCP boundary, meeting **FedRAMP High**, **SOC 2 Type II**, and **ISO/IEC 27001** standards.

---

## 2. Cost Analysis & Budgetary Controls

All storage and query workloads for this Proof of Concept (PoC) are sized around the current corpus of **998.2 KB (~1 MB)** in Google Cloud Storage, with headroom for additional PDFs.

### Monthly Cost Breakdown (US Multi-Region)

| Service / Component | Usage Estimate | Unit Pricing (US) | Estimated Monthly Cost |
| :--- | :--- | :--- | :--- |
| **Cloud Storage (Standard)** | ~1 MB – 10 MB (current: 998.2 KB + future PDFs) | $0.026 / GiB-month (multi-region) | **< $0.01** ($0.00) |
| **BigQuery Storage (Active Logical)** | < 100 MB (metadata, chunks, and vector embeddings) | $0.02 / GiB-month (first 10 GiB free/mo) | **$0.00** (Free Tier) |
| **BigQuery Compute (On-Demand)** | < 10 GiB scanned/mo (vector searches & SQL queries) | $6.25 / TiB scanned (first 1 TiB free/mo) | **$0.00** (Free Tier) |
| **Vertex AI (`text-embedding-005`)** | Conservative PoC ceiling (covers re-indexing & testing) | ~$0.00002 / 1,000 characters | **$5.00** (Buffered Estimate) |
| **Total Estimated Monthly Cost** | | | **~$5.00 / month** |

### Monthly Free Tiers & Billing Notes

* **Monthly Reset:** Google Cloud's "Always Free" allowances reset every month (unused quota does not roll over).
* **BigQuery Compute (SQL Queries):** BigQuery charges by **bytes scanned** (with a 10 MB minimum per table referenced), not per SQL call. The first **1 TiB** scanned per month is free.
* **BigQuery Storage Space:** The first **10 GiB** of active table and vector embedding storage per month is free.
* **Cloud Storage (GCS):** Multi-region (`US`) buckets do not qualify for the 5 GB regional free tier, but at **998.2 KB**, actual monthly storage costs remain under **$0.01/month**.
* **Vertex AI (`text-embedding-005`):** There is no monthly free tier for Vertex AI model calls—every embedding request bills pay-as-you-go. Actual spend for ~1 MB of text is pennies, so the **$5.00/month** allocation serves as a conservative buffer for repeated re-indexing, chunking experiments, and ad-hoc searches.
* **Shared Billing Account Caveat:** BigQuery's 1 TiB query and 10 GiB storage free tiers apply **per GCP billing account**, not per individual project. If `acep-devops-2022` shares a University of Alaska billing account with other active projects, those projects draw from the same monthly free pool.
* **Billing Alerts:** Configure a Google Cloud Billing Budget at **$5.00/month** with alert thresholds at **50% ($2.50)**, **90% ($4.50)**, and **100% ($5.00)** to catch accidental loops or runaway API calls early.

---

## 3. Enforced Financial & Security Guardrails

To prevent runaway agent queries, unexpected infrastructure costs, or credential leaks, the following guardrails are actively enforced in code and CI:

1. **Hard Query Byte Caps (`maximum_bytes_billed`):** The `pdf-extractor` MCP server (`mcp_servers/pdf_extractor/server.py`) enforces a strict **100 MB `maximum_bytes_billed` cap** on every `VECTOR_SEARCH` query. If a query exceeds this threshold, BigQuery aborts it before incurring charges.
2. **Live FinOps Observability:** The Streamlit **FinOps** page (`streamlit/pages/finops.py`) queries `region-us.INFORMATION_SCHEMA.JOBS_BY_PROJECT` to monitor real-time bytes billed and estimated on-demand spend per user and pipeline.
3. **GCP Billing Hard Budgets:** Configure a billing alert in the GCP Console with a monthly ceiling (e.g., `$20.00` or `$50.00`/month) to send immediate email notifications to project administrators if BigQuery, Vertex AI, or GCS usage accelerates.
4. **BigQuery Query Dry-Runs:** Use `--dry_run` in the `bq` CLI before executing complex agent-generated transformations to verify exact byte scan volumes at zero cost:

```bash
bq query --use_legacy_sql=false --dry_run < pipelines/silver/stg_airtable_projects.sql

```

5. **Automated Secret Scanning & Read-Only Audits:** Running `make verify` executes `gitleaks` alongside `sqlfluff` and `pytest` to block accidental secret commits. Repository `.gitignore` rules explicitly exclude local databases, environment files, and credentials:

```plaintext
# .gitignore
*.json
*.db
.env
.gcp/
mcp_servers/*.db

```
