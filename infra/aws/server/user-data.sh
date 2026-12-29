#!/bin/bash
# Paste this into "User data" when you launch the server (infra/aws/README.md, step 6).
# Set DOMAIN first. It runs once, on the first boot.
export DOMAIN=api.goodflows.ai
curl -fsSL https://raw.githubusercontent.com/GoodFlowsAI/openawn/main/infra/aws/server/install.sh | bash
