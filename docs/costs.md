# University of Alaska: GCP Data Governance & Cost Analysis

This document details the data privacy compliance, cost structure, and financial guardrails for deploying **Anthropic Claude on Google Cloud Vertex AI** within the University of Alaska (UA) GCP environment (`acep-devops-2022`).

---

## 1. Data Privacy & Enterprise Compliance

Utilizing Anthropic Claude models via Google Cloud Vertex AI complies fully with the University of Alaska's enterprise data governance and cybersecurity standards:

* **Google Cloud Managed Perimeter:** By deploying through Vertex AI, Google acts as the sole data processor. All prompt inputs, extracted datasets, and generated code remain strictly within the secure GCP project boundary and never route through Anthropic's public APIs.
* **Zero Model Training Policy:** Google Cloud's enterprise agreement legally prohibits using customer data (prompts, completions, or hosted BigQuery datasets) to train foundation models. Neither Google nor Anthropic can access or train on UA research data.
* **Enterprise Security Certifications:** Vertex AI operates within the same compliance perimeter as BigQuery and Cloud Storage, meeting **FedRAMP High**, **SOC 2 Type II**, and **ISO/IEC 27001** standards.
* **KYC / Access Verification Form:** The Anthropic access form in the GCP Console is solely for organizational identity verification (sharing the university's primary contact details). Completing this form **does not** grant Anthropic access to project logs, database queries, or raw documents.

---

## 2. Cost Estimates & Pricing Breakdown

The following tables outline baseline rates and estimated monthly costs for the core GCP services supporting the `arctic-observable` pipeline.

### Vertex AI: Claude Token Pricing

*Prompt caching and batch execution are leveraged to minimize compute expenses during automated schema transformations.*

| Metric | Rate | Details |
| --- | --- | --- |
| **Batch Cache Read Tokens** | `$0.11` / 1M tokens | Applies to cached context windows (0–200,000 tokens in US regions). Significantly reduces repeat processing costs for large prompts. |
| **Standard Input Tokens** | `~$2.00 - $3.00` / 1M tokens | Uncached context inputs (e.g., raw schema dumps, system instructions). |
| **Output Tokens** | `~$10.00 - $15.00` / 1M tokens | Model-generated responses (e.g., completed SQL DDL files, JSON extractions). |

### Infrastructure Storage & Compute Estimates

| Service | Pricing Tier | Estimated Monthly Cost | Notes |
| --- | --- | --- | --- |
| **BigQuery (Compute)** | On-Demand (`$6.25` / TiB) | **$0.00** | The first 1 TiB of query scanning per month is completely free across the project. |
| **BigQuery (Storage)** | Active Logical (`$0.023` / GiB) | **~$23.32** | Estimate based on 1 TiB total storage (the first 10 GiB per month is free). |
| **Cloud Storage (GCS)** | Standard (`$0.0198` / GiB) | **~$9.90** | Estimate based on 500 GiB volume for PDF archives and raw CSV drops. |

---

## 3. Recommended Financial & Security Guardrails

To prevent unexpected cost overruns and safeguard project credentials, the following security practices are enforced:

1. **GCP Billing Hard Budgets:** Configure a billing alert in the GCP Console with a budget ceiling (e.g., `$20.00` or `$50.00`/month) to send immediate email notifications to project administrators if usage accelerates.
2. **BigQuery Query Dry-Runs:** Use the `--dry_run` flag in the `bq` CLI before executing complex transformations to verify exact byte scan volumes prior to incurring charges:
```bash
bq query --use_legacy_sql=false --dry_run < models/02_silver_staging/stg_subtasks.sql

```


3. **Secrets & Credentials Protection:** Ensure the repository `.gitignore` file explicitly excludes local environment configurations and service account credentials:
```text
# .gitignore
*.json
.env
.gcp/

```
