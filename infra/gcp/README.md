# Google Cloud setup

The hosted OpenAwn runs on Google Cloud in Mumbai (`asia-south1`). This folder sets it up once, with plain `gcloud` commands. Self-hosting doesn't need any of it: `docker compose up` stays the self-host path.

| What | Where | Made by |
|---|---|---|
| API | Cloud Run service `openawn-api`, scales to zero | the deploy |
| Worker | Cloud Run worker pool `openawn-worker`, 1 instance always on | the deploy |
| Migrations | Cloud Run job `openawn-migrate`, `alembic upgrade head` before each deploy | the deploy |
| Database | Cloud SQL `openawn-db`: PostgreSQL 17 + pgvector, `db-f1-micro`, daily backups kept 7 days | `steps/4-database.sh` |
| Image | Artifact Registry `openawn`, one image tagged with the commit SHA | `steps/2-registry.sh` |
| Secrets | Secret Manager: `database-url`, then API keys as features need them | `steps/4-database.sh`, you |
| GitHub sign-in | Workload Identity pool `github`: only pushes to `main` of this repository, no key files | `steps/5-github-signin.sh` |
| Accounts | `openawn-run` runs the app; `github-deploy` deploys it | `steps/3-accounts.sh` |

## Before you start

1. A Google account and a Google Cloud billing account. New accounts get a free trial: $300 to spend over 90 days.
2. A project, for example `openawn-prod` (project IDs are global, so take the next free one), linked to that billing account.
3. The gcloud CLI, signed in: `gcloud auth login`.
4. The GitHub CLI, signed in (`gh auth status`): step 5 reads the repository's numeric id.

## Run it

From the repository root:

```bash
DRY_RUN=1 infra/gcp/setup.sh
```

```bash
PROJECT_ID=openawn-prod infra/gcp/setup.sh
```

The first command prints every command and runs none. The second does the setup: about 15 minutes, most of it creating the database. It is safe to run again, because each step skips what already exists. Each step also runs on its own, for example `infra/gcp/steps/4-database.sh`.

At the end it prints four `gh variable set` lines. Run them so the deploy workflow knows the project. They are IDs, not secrets.

## The database URL

Step 4 creates the user `openawn` with a random password and stores the whole URL in the `database-url` secret. The password is never printed or typed. The URL goes through Cloud Run's built-in Cloud SQL connection (a socket under `/cloudsql/`), so the database accepts no connections from the internet:

```
postgresql://openawn:<password>@/openawn?host=/cloudsql/<project>:asia-south1:openawn-db
```

## Adding an API key

For example, the embedding key. `read -s` hides what you paste, and the key goes straight to Secret Manager:

```bash
read -rs KEY && printf '%s' "$KEY" | gcloud secrets create embedding-api-key --data-file - --project openawn-prod; unset KEY
```

```bash
gcloud secrets add-iam-policy-binding embedding-api-key --member serviceAccount:openawn-run@openawn-prod.iam.gserviceaccount.com --role roles/secretmanager.secretAccessor --project openawn-prod
```

Then add `EMBEDDING_API_KEY=embedding-api-key:latest` to the deploy's secret list, in a pull request.

## Costs and the free trial

About $30 a month: the worker about $17–19, the database about $10–14, the API near $0 while traffic is low. During the trial nothing is charged. The trial ends after 90 days or $300, whichever comes first, and then Google stops the services unless the billing account is upgraded to a paid one. Upgrade, or move to startup credits, before that date.

## Rolling back

- API: `gcloud run services update-traffic openawn-api --to-revisions REVISION=100 --region asia-south1`. `gcloud run revisions list --service openawn-api --region asia-south1` lists the revisions.
- Worker and migrations: deploy the previous commit's image again.
- Migrations only go forward. A bad one is fixed by a new migration.
