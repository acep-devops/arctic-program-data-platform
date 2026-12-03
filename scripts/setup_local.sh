#!/usr/bin/env bash
# ==============================================================================
# File: scripts/setup_local.sh
# Purpose: Local Environment Bootstrap and Dependency Provisioner
# Context: One-time setup script for developers and DataOps engineers working on
#          the ARCTIC Proof of Concept (PoC). Installs tools, sets up Python venv,
#          configures pre-commit gitleaks, and initialises GCP auth.
# Connection: Sets up gcloud authentication and quota project for BigQuery and
#             Vertex AI in acep-devops-2022, and exports Antigravity (agy)
#             telemetry variables to route AI observability logs into GCP.
# ==============================================================================
set -e

echo "🚀 Bootstrapping the ARCTIC Data Platform local environment..."

# 1. Check for asdf
if ! command -v asdf &> /dev/null; then
    echo "❌ Error: asdf is not installed. Please install asdf first: https://asdf-vm.com/"
    exit 1
fi

# 2. Install ASDF plugins and lock versions
echo "📦 Installing asdf plugins (Python)..."
asdf plugin add python || true
asdf install

# 3. Setup Python Virtual Environment
echo "🐍 Creating Python virtual environment..."
python -m venv .venv
source .venv/bin/activate
pip install --upgrade pip

# 4. Install and configure pre-commit hooks (Security)
echo "🔒 Setting up gitleaks pre-commit hook..."
pip install pre-commit
pre-commit install
echo "✅ Pre-commit installed. Secrets will be blocked from git commits."

# 5. GCP Authentication Check
echo "☁️ Checking Google Cloud authentication..."
if ! command -v gcloud &> /dev/null; then
    echo "⚠️  gcloud CLI not found. Please install the native Linux gcloud CLI."
    echo "Run: sudo apt-get install google-cloud-cli"
else
    echo "🔑 Please authenticate with your university account:"
    gcloud auth application-default login --no-launch-browser
    gcloud auth application-default set-quota-project acep-devops-2022
fi

# 6. Set up AGY Telemetry
echo "🤖 Configuring Agent Telemetry..."
{
    echo 'export AGY_LOG_EXPORTER="gcp"'
    echo 'export AGY_PROJECT_ID="acep-devops-2022"'
    echo 'export AGY_TELEMETRY_LEVEL="debug"'
    echo 'export AGY_TRACING_ENABLED="true"'
} >> ~/.bashrc
echo "✅ Telemetry hooks added to shell profile. (Run 'source ~/.bashrc' to apply)"

echo "🎉 Setup complete! Run 'source .venv/bin/activate' to start working."
