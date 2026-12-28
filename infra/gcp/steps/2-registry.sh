#!/usr/bin/env bash
# Step 2: the Docker repository the deploy pushes the API image to.
set -euo pipefail
# shellcheck source=../lib.sh
source "$(dirname "$0")/../lib.sh"

step "Docker repository"
if exists gcloud artifacts repositories describe "$REGISTRY" \
  --location "$REGION" --project "$PROJECT_ID"; then
  echo "exists: $REGISTRY"
else
  run gcloud artifacts repositories create "$REGISTRY" \
    --repository-format docker \
    --location "$REGION" \
    --description "OpenAwn API image: the API, the worker and the migrations" \
    --project "$PROJECT_ID"
fi
