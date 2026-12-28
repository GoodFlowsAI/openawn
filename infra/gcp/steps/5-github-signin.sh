#!/usr/bin/env bash
# Step 5: let GitHub Actions on main sign in as github-deploy, with no key files
# (Workload Identity Federation). Then print the repository variables to save.
set -euo pipefail
# shellcheck source=../lib.sh
source "$(dirname "$0")/../lib.sh"

# The numeric repository id, not its name: a renamed or re-created repository
# with the same name can never match.
if [ -n "${GITHUB_REPO_ID:-}" ]; then
  repo_id="$GITHUB_REPO_ID"
elif [ "$DRY_RUN" = "1" ]; then
  repo_id="REPO_ID"
else
  repo_id="$(gh api "repos/$GITHUB_REPO" --jq .id)"
fi
number="$(project_number)"
pool="projects/$number/locations/global/workloadIdentityPools/$WIF_POOL"

step "Identity pool"
if exists gcloud iam workload-identity-pools describe "$WIF_POOL" \
  --location global --project "$PROJECT_ID"; then
  echo "exists: $WIF_POOL"
else
  run gcloud iam workload-identity-pools create "$WIF_POOL" \
    --location global --display-name "GitHub Actions" --project "$PROJECT_ID"
fi

step "GitHub provider: only pushes to main of $GITHUB_REPO"
if exists gcloud iam workload-identity-pools providers describe "$WIF_PROVIDER" \
  --workload-identity-pool "$WIF_POOL" --location global --project "$PROJECT_ID"; then
  echo "exists: $WIF_PROVIDER"
else
  run gcloud iam workload-identity-pools providers create-oidc "$WIF_PROVIDER" \
    --workload-identity-pool "$WIF_POOL" \
    --location global \
    --display-name "OpenAwn main branch" \
    --issuer-uri "https://token.actions.githubusercontent.com" \
    --attribute-mapping "google.subject=assertion.sub,attribute.repository_id=assertion.repository_id,attribute.ref=assertion.ref" \
    --attribute-condition "assertion.repository_id == '$repo_id' && assertion.ref == 'refs/heads/main'" \
    --project "$PROJECT_ID"
fi

step "The repository may act as github-deploy"
run gcloud iam service-accounts add-iam-policy-binding "$DEPLOY_SA" \
  --role roles/iam.workloadIdentityUser \
  --member "principalSet://iam.googleapis.com/$pool/attribute.repository_id/$repo_id" \
  --project "$PROJECT_ID" --format none

step "Save these as GitHub repository variables (IDs, not secrets)"
cat <<EOF
gh variable set GCP_PROJECT_ID --repo $GITHUB_REPO --body $PROJECT_ID
gh variable set GCP_REGION --repo $GITHUB_REPO --body $REGION
gh variable set GCP_WIF_PROVIDER --repo $GITHUB_REPO --body $pool/providers/$WIF_PROVIDER
gh variable set GCP_DEPLOY_SA --repo $GITHUB_REPO --body $DEPLOY_SA
EOF
