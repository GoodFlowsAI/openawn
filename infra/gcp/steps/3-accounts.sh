#!/usr/bin/env bash
# Step 3: the two service accounts and their roles.
#   openawn-run    runs the API, the worker and the migrations
#   github-deploy  deploys them from GitHub Actions
set -euo pipefail
# shellcheck source=../lib.sh
source "$(dirname "$0")/../lib.sh"

make_account() { # name, what it is for
  local email="$1@${PROJECT_ID}.iam.gserviceaccount.com"
  if exists gcloud iam service-accounts describe "$email" --project "$PROJECT_ID"; then
    echo "exists: $email"
  else
    run gcloud iam service-accounts create "$1" --display-name "$2" --project "$PROJECT_ID"
    # A new account takes a few seconds to show up for the role grants below.
    [ "$DRY_RUN" = "1" ] || sleep 10
  fi
}

grant_on_project() { # member, role
  run gcloud projects add-iam-policy-binding "$PROJECT_ID" \
    --member "$1" --role "$2" --condition None --format none
}

step "Service accounts"
make_account openawn-run "Runs the OpenAwn API, worker and migrations"
make_account github-deploy "Deploys OpenAwn from GitHub Actions"

step "Roles: openawn-run"
# Connect to Cloud SQL through Cloud Run's built-in connection.
# Its secrets are granted one by one in step 4, never project-wide.
grant_on_project "serviceAccount:$RUN_SA" roles/cloudsql.client

step "Roles: github-deploy"
# run.admin, not run.developer: the deploy makes the API public with
# --no-invoker-iam-check, which needs run.services.setIamPolicy.
grant_on_project "serviceAccount:$DEPLOY_SA" roles/run.admin
# Lets the deploy look up the Cloud SQL instance it attaches.
grant_on_project "serviceAccount:$DEPLOY_SA" roles/cloudsql.viewer
# Push images to the one repository only.
run gcloud artifacts repositories add-iam-policy-binding "$REGISTRY" \
  --location "$REGION" --member "serviceAccount:$DEPLOY_SA" \
  --role roles/artifactregistry.writer --project "$PROJECT_ID" --format none
# Start Cloud Run pieces that run as openawn-run (and no other account).
run gcloud iam service-accounts add-iam-policy-binding "$RUN_SA" \
  --member "serviceAccount:$DEPLOY_SA" --role roles/iam.serviceAccountUser \
  --project "$PROJECT_ID" --format none
