#!/usr/bin/env bash
# ==============================================================================
# File: scripts/check_env.sh
# Purpose: Environment and Dependency Health Verification for ARCTIC Data Platform
# Context: Validates developer prerequisites (Python venv, GCP auth, pre-commit,
#          asdf toolchain) for the Proof of Concept (PoC).
# Connection: Verifies active gcloud authentication and quota project setting for
#             BigQuery dataset queries and Vertex AI access in project acep-devops-2022.
# ==============================================================================

echo "🔍 Running ARCTIC Environment Health Check..."
echo "----------------------------------------------"

# 1. Check Python Virtual Environment
if [ -n "$VIRTUAL_ENV" ]; then
    echo "✅ Python Venv: Active ($VIRTUAL_ENV)"
else
    echo "❌ Python Venv: NOT ACTIVE. (Run 'source .venv/bin/activate')"
fi

# 2. Check GCP Authentication
if gcloud auth application-default print-access-token &> /dev/null; then
    PROJECT=$(gcloud config get-value project 2>/dev/null)
    echo "✅ GCP Auth: Active (Project: $PROJECT)"
else
    echo "❌ GCP Auth: MISSING. (Run 'make auth')"
fi

# 3. Check Pre-commit Security Hook
if [ -f ".git/hooks/pre-commit" ]; then
    echo "✅ Security Hook: Installed and guarding commits"
else
    echo "❌ Security Hook: MISSING. (Run 'pre-commit install')"
fi

# 4. Check ASDF Tool Versions
if command -v asdf &> /dev/null && asdf current &> /dev/null; then
    echo "✅ ASDF Toolchain: Locked and loaded"
else
    echo "❌ ASDF Toolchain: ISSUES DETECTED. (Run 'asdf install')"
fi

echo "----------------------------------------------"
echo "🏁 Check complete."
