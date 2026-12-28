#!/usr/bin/env bash
# Step 4: Cloud SQL (PostgreSQL 17 with pgvector), the database, its user, and the
# DATABASE_URL secret the API, worker and migrations read.
set -euo pipefail
# shellcheck source=../lib.sh
source "$(dirname "$0")/../lib.sh"

step "Cloud SQL instance (takes about 10 minutes the first time)"
if exists gcloud sql instances describe "$SQL_INSTANCE" --project "$PROJECT_ID"; then
  echo "exists: $SQL_INSTANCE"
else
  # Enterprise edition: the small shared-core tiers (db-f1-micro) exist only there.
  # Daily backups at 21:00 UTC (02:30 in India), 7 kept.
  # No allowed networks: Cloud Run reaches it only through its built-in Cloud SQL
  # connection, which is encrypted, so unencrypted connections are refused.
  # max_connections 50: the API's pool (up to 15 per instance) x 2 instances, plus
  # the worker and the migrate job.
  run gcloud sql instances create "$SQL_INSTANCE" \
    --database-version POSTGRES_17 \
    --edition enterprise \
    --tier "$SQL_TIER" \
    --region "$REGION" \
    --storage-type SSD \
    --storage-size 10GB \
    --backup-start-time 21:00 \
    --retained-backups-count 7 \
    --database-flags max_connections=50 \
    --ssl-mode ENCRYPTED_ONLY \
    --project "$PROJECT_ID"
fi

step "Database"
if exists gcloud sql databases describe "$DB_NAME" \
  --instance "$SQL_INSTANCE" --project "$PROJECT_ID"; then
  echo "exists: $DB_NAME"
else
  run gcloud sql databases create "$DB_NAME" --instance "$SQL_INSTANCE" --project "$PROJECT_ID"
fi

step "Database user and the database-url secret"
if exists gcloud secrets describe database-url --project "$PROJECT_ID"; then
  echo "exists: database-url (the password is left as it is)"
elif [ "$DRY_RUN" = "1" ]; then
  echo "+ gcloud sql users create $DB_USER --instance $SQL_INSTANCE --password <new random password>"
  echo "+ gcloud secrets create database-url --data-file - <the URL with that password>"
else
  # A new random password goes to the user and, inside the URL, straight into
  # Secret Manager. It is never printed. Hex is letters and digits: no URL escaping.
  password="$(openssl rand -hex 24)"
  if grep -qx "$DB_USER" < <(gcloud sql users list --instance "$SQL_INSTANCE" \
    --project "$PROJECT_ID" --format 'value(name)'); then
    gcloud sql users set-password "$DB_USER" --instance "$SQL_INSTANCE" \
      --password "$password" --project "$PROJECT_ID"
  else
    gcloud sql users create "$DB_USER" --instance "$SQL_INSTANCE" \
      --password "$password" --project "$PROJECT_ID"
  fi
  printf '%s' "postgresql://${DB_USER}:${password}@/${DB_NAME}?host=/cloudsql/${SQL_CONNECTION}" |
    gcloud secrets create database-url --data-file - --project "$PROJECT_ID"
  unset password
  echo "created: user $DB_USER and secret database-url"
fi

step "openawn-run may read database-url"
run gcloud secrets add-iam-policy-binding database-url \
  --member "serviceAccount:$RUN_SA" --role roles/secretmanager.secretAccessor \
  --project "$PROJECT_ID" --format none
