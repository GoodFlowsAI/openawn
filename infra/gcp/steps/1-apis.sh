#!/usr/bin/env bash
# Step 1: turn on the Google Cloud APIs OpenAwn uses.
set -euo pipefail
# shellcheck source=../lib.sh
source "$(dirname "$0")/../lib.sh"

step "APIs"
# run: Cloud Run · artifactregistry: the image · sqladmin: Cloud SQL and its connection
# secretmanager: keys · iam, iamcredentials, sts: GitHub Actions sign-in without keys
run gcloud services enable \
  run.googleapis.com \
  artifactregistry.googleapis.com \
  sqladmin.googleapis.com \
  secretmanager.googleapis.com \
  iam.googleapis.com \
  iamcredentials.googleapis.com \
  sts.googleapis.com \
  cloudresourcemanager.googleapis.com \
  --project "$PROJECT_ID"
