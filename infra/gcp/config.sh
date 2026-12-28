# Settings for the Google Cloud scripts. Every script in this folder reads them.
# Override any of them from the environment, for example:
#   PROJECT_ID=openawn-prod-2 infra/gcp/setup.sh
# shellcheck shell=bash disable=SC2034  # the variables are used by the scripts that source this file

PROJECT_ID="${PROJECT_ID:-openawn-prod}"
REGION="${REGION:-asia-south1}" # Mumbai
GITHUB_REPO="${GITHUB_REPO:-GoodFlowsAI/openawn}"

# Docker repository for the API image (one image: API, worker and migrations)
REGISTRY="openawn"

# Database: Cloud SQL for PostgreSQL 17 with pgvector
SQL_INSTANCE="openawn-db"
SQL_TIER="${SQL_TIER:-db-f1-micro}" # shared core, 0.6 GB; db-g1-small is the next size
SQL_CONNECTION="${PROJECT_ID}:${REGION}:${SQL_INSTANCE}"
DB_NAME="openawn"
DB_USER="openawn"

# Service accounts: one runs the app, one deploys it from GitHub Actions
RUN_SA="openawn-run@${PROJECT_ID}.iam.gserviceaccount.com"
DEPLOY_SA="github-deploy@${PROJECT_ID}.iam.gserviceaccount.com"

# GitHub Actions sign-in (Workload Identity Federation)
WIF_POOL="github"
WIF_PROVIDER="openawn"
