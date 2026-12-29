#!/usr/bin/env bash
# Sets up the OpenAwn server on Ubuntu 24.04. Runs as root on the first boot (user-data.sh).
# Safe to run again: it refreshes the server files from GitHub and keeps the settings.
#   sudo DOMAIN=api.goodflows.ai bash install.sh
set -euo pipefail
: "${DOMAIN:?set DOMAIN, for example DOMAIN=api.goodflows.ai}"
IMAGE=${IMAGE:-ghcr.io/goodflowsai/openawn-api:main}
AWS_REGION=${AWS_REGION:-ap-south-1}
FILES_URL=${FILES_URL:-https://raw.githubusercontent.com/GoodFlowsAI/openawn/main/infra/aws/server}

# Docker, jq and the AWS CLI. unattended-upgrades installs security updates every day.
export DEBIAN_FRONTEND=noninteractive
apt-get update -q
apt-get install -y -q docker.io docker-compose-v2 jq unattended-upgrades
snap list aws-cli >/dev/null 2>&1 || snap install aws-cli --classic
systemctl enable --now docker unattended-upgrades

mkdir -p /opt/openawn
cd /opt/openawn
for file in compose.yml Caddyfile update.sh write-env.sh openawn-update.service openawn-update.timer; do
  curl -fsSL "$FILES_URL/$file" -o "$file"
done
chmod 755 update.sh write-env.sh
printf 'DOMAIN=%s\nIMAGE=%s\nAWS_REGION=%s\n' "$DOMAIN" "$IMAGE" "$AWS_REGION" > .env

install -m 644 openawn-update.service openawn-update.timer /etc/systemd/system/
systemctl daemon-reload
systemctl enable --now openawn-update.timer
echo "Installed. Watch the first deploy with: sudo journalctl -fu openawn-update"
