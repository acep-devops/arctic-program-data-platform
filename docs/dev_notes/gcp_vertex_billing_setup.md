# GCP Vertex AI & Billing Observability Setup

This document records the setup steps completed to configure Google Cloud Platform (`acep-devops-2022`), enable Vertex AI and BigQuery APIs, configure billing tracking, and run the Streamlit real-time cost tracker.

---

## 1. Fix the `ImportError: cannot import name 'genai' from 'google'`

That error occurs when the new **`google-genai`** package is not installed in your active Python virtual environment (or if an older legacy package like `google-generativeai` is installed instead).

Run the following inside your project's active virtual environment:

```bash
# Make sure your virtual environment is active (e.g., source .venv/bin/activate)
pip uninstall -y google-generativeai
pip install -U google-genai streamlit
```

Verify the installation before launching Streamlit:

```bash
python -c "from google import genai; print(genai.__file__)"
```

---

## 2. GCP CLI & Account Configuration

1. **Authenticate CLI & Application Default Credentials (ADC):**
   * `gcloud auth login` authenticates terminal commands (`gcloud`, `bq`).
   * `gcloud auth application-default login` authenticates local Python/Streamlit applications.
   * For University of Alaska (`agreer5@alaska.edu`) Google Workspace sessions, refresh both when the session expires using:
     ```bash
     gcloud auth login --update-adc --no-launch-browser
     ```

2. **Verify Active Account & Project:**
   ```bash
   gcloud config list
   ```
   Expected `[core]` output:
   * `account = agreer5@alaska.edu`
   * `project = acep-devops-2022`

---

## 3. Enabled GCP APIs

All four required pay-as-you-go APIs were enabled on `acep-devops-2022` ($0 idle cost):

```bash
gcloud services enable \
  aiplatform.googleapis.com \
  bigquery.googleapis.com \
  bigqueryconnection.googleapis.com \
  bigquerydatatransfer.googleapis.com \
  --project=acep-devops-2022
```

* **`aiplatform.googleapis.com`**: Vertex AI / Gemini Platform (Gemini models & `text-embedding-005`).
* **`bigquery.googleapis.com`**: BigQuery data warehouse & SQL engine.
* **`bigqueryconnection.googleapis.com`**: Allows BigQuery ML to invoke remote Vertex AI models.
* **`bigquerydatatransfer.googleapis.com`**: Handles scheduled data transfers and GCP billing exports.

Verified BigQuery CLI connectivity via dry-run ($0 cost):

```bash
bq query --use_legacy_sql=false --dry_run "SELECT 1"
```

---

## 4. Two-Tier Cost Observability Setup

### Tier A: Official Cloud Spend (BigQuery Billing Export & Budget Alerts)
1. **Create a US multi-region BigQuery dataset:**
   ```bash
   bq --location=US mk --dataset acep-devops-2022:billing_export
   ```
2. **Enable Detailed Usage Cost Export:**
   * In the GCP Console, navigate to **Billing > Billing export > BigQuery export**.
   * Click **Edit settings** under **Detailed usage cost**, select project `acep-devops-2022` and dataset `billing_export`, and click **Save**.
   * *Note:* Official billing rows take 24–48 hours to begin populating in `billing_export.gcp_billing_export_resource_v1_*`.
3. **Configure Safety Budget Alert:**
   * Navigate to **Billing > Budgets & alerts**, create a monthly budget ($10–$25), and set email alerts at 50%, 90%, and 100%.

### Tier B: Instant Prompt Cost in Streamlit (`usage_metadata`)
Because official GCP billing exports have a multi-hour delay, `streamlit/app.py` calculates exact per-prompt costs immediately from `response.usage_metadata` returned by the `google-genai` SDK:

* **Input cost:** `(prompt_token_count / 1_000_000) * input_rate`
* **Output cost:** `(candidates_token_count / 1_000_000) * output_rate`

### Cost Guardrails
* Avoid deploying 24/7 endpoints, Vector Search indexes, or Provisioned Throughput—stick to on-demand `generate_content` and `text-embedding-005` API calls.
* Keep `maximum_bytes_billed` enforced on BigQuery queries.
* Keep Google Search/Maps grounding disabled unless explicitly needed.
