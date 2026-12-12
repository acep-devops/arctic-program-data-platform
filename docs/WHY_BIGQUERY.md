# Architectural Decision: Hybrid BigQuery Pipeline vs. Fully In-House Stack

## Decision Summary

We use a **hybrid architecture** that pairs **GCP (BigQuery + Vertex AI)** for weekly batch data processing with **on-premises RCS infrastructure (Garage S3 + Portainer)** for storage and interactive dashboard hosting. 

While our local stack already includes the reverse proxies, identity provider, and object storage needed to run everything in-house, keeping BigQuery as our weekly backend warehouse eliminates custom pipeline plumbing and lowers long-term maintenance overhead at near-$0 cost.

---

## Stack Comparison

Both designs share the exact same public edge, authentication, storage, and dashboard serving layers. The only difference is where weekly data ingestion, SQL transformations, and PDF/AI extraction run.

| Layer | Option A: Hybrid with BigQuery *(Chosen)* | Option B: Fully In-House without BigQuery |
| :--- | :--- | :--- |
| **Public Edge & VPN** | **GCP:** Caddy + Headscale tunnel into RCS | **GCP:** Caddy + Headscale tunnel into RCS |
| **Internal Routing & SSO** | **Portainer:** Traefik + Keycloak (`oauth2-proxy`) | **Portainer:** Traefik + Keycloak (`oauth2-proxy`) |
| **App Hosting** | **Portainer:** Stateless Streamlit containers | **Portainer:** Stateless Streamlit containers |
| **Shared File Storage** | **RCS Server:** Garage S3 (holds final `.parquet` files) | **RCS Server:** Garage S3 (holds raw files + final `.parquet` files) |
| **Weekly Ingestion & Prep** | **BigQuery:** Managed SQL tables, schemas, and history | **Portainer:** Custom scheduled worker container (Cron/Ofelia + Python) |
| **Messy PDF / AI Parsing** | **Vertex AI** called via BigQuery/pipeline | **Portainer worker** calling Vertex AI API directly (or local GPU) |
| **Dashboard Query Engine** | **Embedded DuckDB** inside Streamlit reading Garage S3 | **Embedded DuckDB** inside Streamlit reading Garage S3 |
| **Maintenance ("Bus Factor")** | **Low:** Google manages warehouse uptime, backups, and retries | **Higher:** Team maintains the scheduler, error handling, and state tracking |
| **Monthly Cost** | **$0** (within free tier) + pennies for Vertex AI prompts | **$0** infra + pennies for Vertex AI API calls |

---

## Data Flow

### Option A: Hybrid with BigQuery *(Recommended)*

```text
Airtable / Raw PDFs ──► GCP (BigQuery + Vertex AI) [Weekly Batch]
                               │
                               ▼ (Exports clean .parquet)
                        RCS Garage S3 ◄── R & Python Researchers
                               │
                               ▼ (Read via DuckDB + @st.cache_data)
                        Portainer (Traefik + Keycloak + Streamlit)
                               │
                               ▼
                        GCP (Caddy + Headscale) ──► End Users
```

### Option B: Fully In-House without BigQuery

```text
Airtable / Raw PDFs ──► RCS Garage S3 (Raw Bucket)
                               │
                               ▼ (Weekly Cron/Ofelia Container in Portainer)
                        Python Worker ──► Calls Vertex AI API
                               │
                               ▼ (Writes clean .parquet)
                        RCS Garage S3 (Clean Bucket) ◄── R & Python Researchers
                               │
                               ▼ (Read via DuckDB + @st.cache_data)
                        Portainer (Traefik + Keycloak + Streamlit)
                               │
                               ▼
                        GCP (Caddy + Headscale) ──► End Users
```

---

## Key Rationale

* **Zero pipeline plumbing to maintain:** Building Option B requires maintaining a container scheduler (such as Ofelia or Prefect) in Portainer, writing retry logic for failed API calls on messy PDFs, and managing raw-to-clean state tracking manually. BigQuery handles table storage, schema history, and SQL transformations natively.
* **Best of both worlds on cost:** Because BigQuery only runs once a week and exports a static `.parquet` artifact to Garage S3, Streamlit dashboards (behind Traefik, Keycloak, and GCP Caddy/Headscale) serve unlimited user interactions without triggering live cloud queries.
* **Clean FinOps boundary & researcher access:** Billing alerts and daily query quota caps stay centralized in GCP, while Python and R researchers read from a fast, free local S3 endpoint on our RCS server without needing GCP credentials.

---

## FinOps Note: GCP Free-Tier Billing Scope

BigQuery’s permanent monthly free tier (**10 GiB of storage** and **1 TiB of query processing**) applies **per Cloud Billing account**, not per individual GCP project:

* If multiple department GCP projects share a single university Cloud Billing account, they share that single 10 GiB / 1 TiB monthly free pool.
* If a grant or project has its own dedicated Cloud Billing account, it receives its own independent free tier.

Even on a shared university billing account, running weekly batch transforms on small project datasets consumes a negligible fraction of 1 TiB, keeping BigQuery usage at **$0/month** while minimizing operational maintenance.


---

Skipping BigQuery would trade roughly **2–4 hours of setup work** (just adding a Garage S3 export step to your existing GCP setup) for **16–24 hours of custom engineering upfront**—plus **2–4 hours a month** of ongoing maintenance and a much higher risk of silent failures after you hand the project off.

### Upfront Effort Breakdown (Building Without BigQuery)

Because BigQuery normally handles table state, schema enforcement, retries, and history out of the box, removing it means you have to build and test five pieces of plumbing yourself on your RCS/Portainer stack:

| Engineering Task | What You Have to Build Manually | Est. Time |
| --- | --- | --- |
| **1. Incremental State Tracking** | Build logic (e.g., using Python's `dlt` library or a local SQLite/manifest file in S3) to remember which Airtable rows and PDFs were already processed so you don't pay Vertex AI to re-parse old files every week. | **4–6 hrs** |
| **2. API Retry & Atomic Write Guards** | Write exponential backoff for Vertex AI rate limits, error logging for corrupted PDFs, and safe file-swapping in Garage S3 so a mid-script crash doesn't overwrite your live Streamlit Parquet file with half-written data. | **4–6 hrs** |
| **3. Defensive Schema Validation** | Write validation rules (`pydantic` or `pandera`) to catch Airtable quirks—like when a collaborator adds a column, renames a field, or turns a number column into text—before it crashes DuckDB in Streamlit. | **3–5 hrs** |
| **4. Portainer Job Scheduling & Alerts** | Deploy a Docker scheduler like **Ofelia** or **Supercronic** in Portainer, configure no-overlap locks, and wire up email/Slack webhooks so you actually find out if a weekly run fails. | **3–4 hrs** |
| **5. Versioning & Rollback Scripts** | Replicate BigQuery's automatic 7-day table history by writing timestamped Parquet snapshots to Garage S3 along with a cleanup script to prune old versions. | **2–3 hrs** |
| **Total Upfront Build** |  | **16–24 hrs** *(2–4 weeks part-time)* |

---

### Ongoing Effort & Handoff Comparison

* **With BigQuery (Your Chosen Path):**
* **Setup remaining:** ~2–4 hours to add the weekly Parquet export to Garage S3 and point Streamlit at it.
* **Monthly maintenance:** ~15 minutes checking your GCP billing/quota dashboard.
* **Handoff risk:** Low—any future student or researcher who knows basic SQL can inspect the BigQuery tables and understand the pipeline in an afternoon.


* **Without BigQuery (All In-House):**
* **Monthly maintenance:** ~2–4 hours debugging Airtable schema drift, checking container logs, and re-running failed PDF batches.
* **Handoff risk:** High—whoever takes over the lab's dashboards has to reverse-engineer your custom Python state-tracking, scheduler labels, and recovery scripts.
