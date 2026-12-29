#!/usr/bin/env bash
# Writes app.env, the settings the API and the worker read. Everything comes from AWS:
#   - each value under /openawn/env/ in Parameter Store, for example /openawn/env/EMBEDDING_API_KEY
#   - DATABASE_URL, built from the password RDS keeps in Secrets Manager
#   - APP_VERSION, the commit the image was built from (the /health endpoint reports it)
# Nothing is printed, and app.env is readable only by root.
set -euo pipefail
cd "${OPENAWN_DIR:-/opt/openawn}"
# shellcheck source=/dev/null
source .env
export AWS_DEFAULT_REGION="$AWS_REGION"

param() { aws ssm get-parameter --name "$1" --query Parameter.Value --output text; }

db_host=$(param /openawn/db/host)
db_secret=$(aws secretsmanager get-secret-value --secret-id "$(param /openawn/db/secret-arn)" \
  --query SecretString --output text)
db_user=$(jq -r .username <<<"$db_secret")
db_password=$(jq -r '.password | @uri' <<<"$db_secret")
version=$(docker image inspect "$IMAGE" \
  --format '{{ index .Config.Labels "org.opencontainers.image.revision" }}')

umask 077
{
  echo "DATABASE_URL=postgresql://${db_user}:${db_password}@${db_host}:5432/openawn?sslmode=require"
  echo "APP_VERSION=${version}"
  aws ssm get-parameters-by-path --path /openawn/env/ --with-decryption \
    --query 'Parameters[].[Name,Value]' --output text |
    while IFS=$'\t' read -r name value; do echo "${name##*/}=${value}"; done
} > app.env.new
mv app.env.new app.env
