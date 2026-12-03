#!/usr/bin/env bash
# ==============================================================================
# File: scripts/setup_gcp.sh
# Purpose: Idempotently configures the BigQuery <-> Vertex AI & GCS connection
#          for the ARCTIC Data Platform PoC (Phase 1 CLI provisioning).
# Usage:   Run once via `make setup-gcp` (safe to re-run without breaking state).
# ==============================================================================

# Fail fast on errors:
#   -e: Exit immediately if any command returns a non-zero status.
#   -u: Treat unset variables as an error and exit.
#   -o pipefail: Catch errors inside piped commands (e.g., bq | python3).
set -euo pipefail

# --- Configuration Variables --------------------------------------------------
PROJECT_ID="acep-devops-2022" # Target GCP project hosting BigQuery & Vertex AI
LOCATION="US"                 # Must match the region/multi-region of your BQ dataset
CONN_ID="vertex_ai_conn"      # Name of the BigQuery external connection to create

# --- 1. Enable Required GCP API -----------------------------------------------
# Enables the BigQuery Connection API so BigQuery can communicate with external
# services like Vertex AI and Cloud Storage Object Tables.
gcloud services enable bigqueryconnection.googleapis.com \
  --project="$PROJECT_ID"

# --- 2. Create the BigQuery Cloud Resource Connection -------------------------
# Creates a CLOUD_RESOURCE connection inside BigQuery. GCP automatically mints
# a dedicated, Google-managed service account for this connection.
# `|| true` makes this step idempotent: if the connection already exists, the
# error is ignored and the script continues cleanly.
bq mk --connection \
  --location="$LOCATION" \
  --project_id="$PROJECT_ID" \
  --connection_type=CLOUD_RESOURCE \
  "$CONN_ID" || true

# --- 3. Extract the Connection's Auto-Generated Service Account ---------------
# Queries BigQuery for the connection's metadata in JSON format, then pipes it
# to Python to extract the `serviceAccountId` email address.
SA_EMAIL=$(
  bq show --format=prettyjson --connection "$PROJECT_ID.$LOCATION.$CONN_ID" \
  | python3 -c "import sys, json; print(json.load(sys.stdin)['cloudResource']['serviceAccountId'])"
)

# --- 4. Grant IAM Permissions to the Connection Service Account ---------------
# Allows BigQuery ML (`AI.GENERATE_EMBEDDING`, remote models) to invoke
# Vertex AI endpoints (e.g., `text-embedding-005`) inside the project.
gcloud projects add-iam-policy-binding "$PROJECT_ID" \
  --member="serviceAccount:$SA_EMAIL" \
  --role="roles/aiplatform.user"

# Allows BigQuery Object Tables (`raw_pdf_reports`) to read PDF files stored
# in the raw GCS bucket without copying or egressing data.
gcloud storage buckets add-iam-policy-binding gs://acep-arctic-raw \
  --member="serviceAccount:$SA_EMAIL" \
  --role="roles/storage.objectViewer"

# --- 5. Confirmation Output ---------------------------------------------------
# Prints the fully qualified connection ID (used in SQL `REMOTE WITH CONNECTION`)
# and the service account email that received the IAM bindings.
echo "✅ Connection ready: $PROJECT_ID.$LOCATION.$CONN_ID ($SA_EMAIL)"
