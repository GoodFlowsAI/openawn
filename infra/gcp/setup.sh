#!/usr/bin/env bash
# One-time Google Cloud setup for OpenAwn (see README.md). Safe to run again:
# every step skips what already exists.
#
#   DRY_RUN=1 infra/gcp/setup.sh   # print every command, run nothing
#   infra/gcp/setup.sh             # do it
set -euo pipefail

steps="$(dirname "$0")/steps"

"$steps/1-apis.sh"
"$steps/2-registry.sh"
"$steps/3-accounts.sh"
"$steps/4-database.sh"
"$steps/5-github-signin.sh"
