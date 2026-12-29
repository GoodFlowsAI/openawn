#!/usr/bin/env bash
# Runs every minute (openawn-update.timer). When GitHub has published a newer image, it
# rewrites app.env and restarts the app: migrations first, then the API and the worker.
# If a step fails, the old version keeps running and the update is tried again next minute.
#
# After changing a value in Parameter Store, apply it now with: sudo /opt/openawn/update.sh --force
set -euo pipefail
cd "${OPENAWN_DIR:-/opt/openawn}"
# shellcheck source=/dev/null
source .env

docker pull --quiet "$IMAGE" >/dev/null
current=$(docker image inspect "$IMAGE" --format '{{.Id}}')
if [[ "$current" == "$(cat deployed 2>/dev/null || true)" && "${1:-}" != "--force" ]]; then
  exit 0
fi

./write-env.sh
docker compose up --detach --remove-orphans
echo "$current" > deployed
docker image prune --force >/dev/null
echo "Running $(grep '^APP_VERSION=' app.env)"
