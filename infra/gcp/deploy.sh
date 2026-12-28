#!/usr/bin/env bash
# Deploy one image: migrations first, then the API, then the worker, then check /health.
# Any failed step stops the deploy; until the API step, the running version is untouched.
#
# GitHub Actions runs it on every merge to main (.github/workflows/deploy.yml).
# By hand:  infra/gcp/deploy.sh asia-south1-docker.pkg.dev/openawn-prod/openawn/api:<commit sha>
# DRY_RUN=1 prints every command and runs none.
set -euo pipefail
# shellcheck source=lib.sh
source "$(dirname "$0")/lib.sh"

image="${1:?usage: deploy.sh IMAGE}"

# The secrets the app reads, as ENV_NAME=secret-name:version. Add API keys here as
# features need them (README.md, "Adding an API key").
APP_SECRETS="DATABASE_URL=database-url:latest"

step "Migrations: alembic upgrade head"
run gcloud run jobs deploy openawn-migrate \
  --image "$image" --region "$REGION" --project "$PROJECT_ID" \
  --service-account "$RUN_SA" \
  --set-cloudsql-instances "$SQL_CONNECTION" \
  --set-secrets "$APP_SECRETS" \
  --command alembic --args upgrade,head \
  --cpu 1 --memory 512Mi \
  --max-retries 0 --task-timeout 10m \
  --execute-now --wait --quiet

step "API"
# Public without an allUsers grant (--no-invoker-iam-check): the widget calls it from
# any website. At most 2 instances, which keeps the database under its 50 connections.
run gcloud run deploy openawn-api \
  --image "$image" --region "$REGION" --project "$PROJECT_ID" \
  --service-account "$RUN_SA" \
  --add-cloudsql-instances "$SQL_CONNECTION" \
  --set-secrets "$APP_SECRETS" \
  --port 8000 --cpu 1 --memory 1Gi \
  --min-instances 0 --max-instances 2 --cpu-boost \
  --no-invoker-iam-check \
  --quiet

step "Worker: one instance, always on (it polls the jobs table every second)"
run gcloud run worker-pools deploy openawn-worker \
  --image "$image" --region "$REGION" --project "$PROJECT_ID" \
  --service-account "$RUN_SA" \
  --add-cloudsql-instances "$SQL_CONNECTION" \
  --set-secrets "$APP_SECRETS" \
  --command python --args=-m,app.worker \
  --cpu 1 --memory 1Gi --instances 1 \
  --quiet

step "Health check"
if [ "$DRY_RUN" = "1" ]; then
  url="https://openawn-api-example.a.run.app"
else
  url="$(gcloud run services describe openawn-api \
    --region "$REGION" --project "$PROJECT_ID" --format 'value(status.url)')"
fi
run curl --fail --silent --show-error --retry 5 --retry-delay 3 --retry-all-errors "$url/health"
echo
echo "Deployed $image"
echo "API: $url"
