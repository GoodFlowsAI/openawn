# Helpers for the Google Cloud scripts. Source it; it loads config.sh too.
# DRY_RUN=1 prints every command instead of running it, and assumes nothing exists yet.
# shellcheck shell=bash

# shellcheck source=config.sh
source "$(dirname "${BASH_SOURCE[0]}")/config.sh"

DRY_RUN="${DRY_RUN:-0}"

# Print a command (quoted, so it can be copied), then run it unless this is a dry run.
run() {
  printf '+'
  printf ' %q' "$@"
  printf '\n'
  if [ "$DRY_RUN" != "1" ]; then
    "$@"
  fi
}

# True if the command succeeds. Used with `describe` to skip what already exists.
exists() {
  if [ "$DRY_RUN" = "1" ]; then
    return 1
  fi
  "$@" >/dev/null 2>&1
}

step() {
  printf '\n== %s\n' "$1"
}

# A value that only Google Cloud knows, or a placeholder in a dry run.
project_number() {
  if [ "$DRY_RUN" = "1" ]; then
    echo "PROJECT_NUMBER"
  else
    gcloud projects describe "$PROJECT_ID" --format 'value(projectNumber)'
  fi
}
