
# System Architecture & Design Decisions

## Overview

This project uses a **hybrid cloud-and-local architecture** that separates **scheduled data processing and AI extraction (GCP)** from **storage and interactive dashboard serving (local Proxmox + Garage S3)**.

```text
[1. Airtables]
       │  (Weekly extract: records + raw PDF attachments)
       ▼
[2. GCP Cloud Storage (GCS Bucket)]
       │  (Raw landing zone & staging files)
       ▼
[3. BigQuery + Vertex AI / BQML]
       │  (SQL cleaning, joins, & AI extraction from PDFs)
       │
       ├──► Exports clean .parquet ──► [4. RTI Storage: Garage S3]
       │                                      │
       │                        ┌─────────────┴─────────────┐
       │                        ▼                           ▼
       │          [5a. Observable Container]   [5b. Streamlit Container]
       │           (Static UI + DuckDB-Wasm)    (Python: AI & FinOps)
       │                        │                           │
       │                        └─────────────┬─────────────┘
       │                                      ▼
       └── (Live FinOps / Vertex AI) ──► [Traefik + Keycloak on VM]
                                              │
                                              ▼
                                    [GCP: Caddy + Headscale] ──► Users

```

---

## Why This Architecture Was Chosen

### 1. Long-Term Maintainability & Low "Bus Factor"

* **Managed backend infrastructure:** BigQuery and Vertex AI are fully managed, serverless services. There are no database VMs to patch, no local GPU servers to maintain, and no complex self-hosted orchestration clusters that break if a maintainer leaves the lab.
* **Stateless application container:** The Streamlit frontend runs in Docker on an isolated Proxmox Portainer Agent VM with no local database volumes. If the container restarts or moves to another host, zero state or data is lost.
* **Clear failure boundaries:** Because the weekly data pipeline and the live web app are decoupled at Garage S3, a failed weekly data sync never takes down the live dashboard, and high user traffic in Streamlit never affects backend data processing.

### 2. FinOps & Predictable Near-$0 Costs

* **Zero live cloud queries:** The Streamlit application **never** queries BigQuery directly. User interactions and filter changes read from a static `.parquet` file stored locally in Garage S3, preventing runaway query bills from open browser tabs.
* **Free-tier BigQuery footprint:** Batch loading data into BigQuery and exporting results out are free operations. Running transformations once a week keeps usage well within BigQuery's permanent monthly free tier (**10 GiB storage** and **1 TiB query processing** per month).
* **Scoped AI spend:** Vertex AI only processes new or updated weekly records rather than reprocessing historical data.
* **Guardrails:** A custom daily query quota is enforced in GCP IAM & Admin to cap BigQuery usage inside the free tier.

### 3. Multi-Language Research Compatibility (Python & R)

* Exporting the finished dataset as **Parquet** in Garage S3 creates a single, standardized source of truth.
* Both **Python** researchers (via `duckdb`, `polars`, or `pandas`) and **R** researchers (via `duckdb` or `arrow`) can query the exact same clean tables directly from Garage S3 without needing GCP service account keys or IAM permissions.

### 4. Campus Network & Hosting Efficiency

* **Compute where it fits:** Always-on dashboard hosting runs on existing department Proxmox hardware at $0/month, while bursty AI and SQL workloads run on-demand in GCP.
* **Clean public access:** Traffic routes through a lightweight GCP VM running **Caddy** and **Headscale**, providing automatic HTTPS and access control without opening inbound firewall ports on the campus network.


Runs scheduled SQL jobs natively and calls Vertex AI / GPU models directly inside SQL.
---

## Operational Workflow

1. **Weekly Ingestion & AI Processing (GCP):** A scheduled job pulls updates from Airtable, runs PDF/text extraction via Vertex AI, and updates the master tables in BigQuery.
2. **Weekly Artifact Export:** The final step of the job exports the clean, dashboard-ready table as a `.parquet` file to Garage S3.
3. **Dashboard Serving (Local):** The Streamlit container reads the Parquet file from Garage S3 via embedded DuckDB, caching results in memory (`@st.cache_data`) so concurrent users share a single copy in RAM.


# Replace BigQuery in house 

To replace BigQuery completely in-house, you have to assemble five separate layers across your GCP edge, RCS Portainer, and RCS Garage Storage server:

```plaintext
[Internet User]
       │
       ▼
[GCP: Caddy + Headscale]      ──► Public HTTPS & VPN tunnel into campus network
       │
       ▼
[RCS VM: Traefik]             ──► Internal reverse proxy routing subdomains
       │
       ├──► [Keycloak + OAuth2-Proxy]  (Replaces GCP IAM / Login Permissions)
       │
       ▼
[RCS Portainer Containers]
  ├── Streamlit App           ──► Reads Parquet via embedded DuckDB (Replaces BQ Read)
  ├── Scheduled Worker        ──► Cron/Ofelia container running Python/R + AI API (Replaces BQ Jobs)
  └── Optional SQL Server     ──► ClickHouse / Trino / DuckLake + Postgres (Replaces BQ Multi-User SQL)
       │
       ▼
[RCS Server: Garage S3]       ──► Stores raw files & Parquet tables (Replaces BQ Storage)
```
