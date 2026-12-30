# OpenAwn on AWS (Mumbai)

The hosted OpenAwn runs in AWS Mumbai (`ap-south-1`) on two pieces:

| Piece | What | About $ a month |
| --- | --- | --- |
| Database | Amazon RDS for PostgreSQL 17 (`db.t4g.micro`, 20 GB), with pgvector and daily backups | 15 |
| Server | One EC2 machine (`t4g.small`, Ubuntu 24.04) running the API, the worker and Caddy (HTTPS) | 12 |
| Public address | One Elastic IP | 4 |
| Password store | The RDS password, kept by RDS in Secrets Manager | 0.40 |

Prices are approximate. Self-hosting is unchanged: `docker compose up` at the repo root.

## How a deploy works

Merge to `main` → GitHub runs CI → builds the image for the server (arm64) → publishes it to
`ghcr.io/goodflowsai/openawn-api` → the server checks every minute, pulls the new image, runs the
migrations, then restarts the API and the worker → GitHub waits until `/health` reports the new commit.

The server pulls; GitHub never holds an AWS key. The server files are in [`server/`](server/):

| File | Job |
| --- | --- |
| `user-data.sh` | Pasted into EC2 at launch; runs `install.sh` on the first boot |
| `install.sh` | Installs Docker, the AWS CLI and daily security updates, then starts the update timer |
| `openawn-update.timer`, `.service` | Run `update.sh` every minute |
| `update.sh` | If a newer image exists: write settings, run migrations, restart the API and the worker |
| `write-env.sh` | Builds `app.env` from Parameter Store and the RDS password in Secrets Manager |
| `compose.yml`, `Caddyfile` | The containers: migrate, api, worker, caddy |

## One-time setup in the AWS console

Everything is in Mumbai (`ap-south-1`). Names matter: the scripts use them.

1. **Security groups** (EC2 → Security groups):
   - `openawn-server`: inbound HTTP (80) and HTTPS (443) from anywhere (IPv4 and IPv6). No SSH.
   - `openawn-db`: inbound PostgreSQL (5432) from the `openawn-server` group only.
2. **Database** (RDS → Create database): Standard create, PostgreSQL 17, Free tier template if
   offered, `db.t4g.micro`, 20 GB gp3, storage autoscaling off, single-AZ.
   - Master username `openawn`, credentials **Managed in AWS Secrets Manager** (nobody sees the password).
   - Public access **No**, security group `openawn-db` only.
   - Additional configuration: initial database name `openawn`, backups kept 1 day (the most
     the AWS free plan allows; raise it to 7 after upgrading), deletion protection on.
3. **Parameter Store** (Systems Manager → Parameter Store), all type String unless noted:
   - `/openawn/db/host`: the RDS endpoint (RDS → the database → Endpoint).
   - `/openawn/db/secret-arn`: the RDS secret's ARN (RDS → the database → Configuration → Master credentials ARN).
   - `/openawn/env/EMBEDDING_MODEL`: for example `voyage-4/1024`.
   - `/openawn/env/EMBEDDING_API_KEY`: **SecureString**. Type the key in yourself.
   - `/openawn/env/APP_URL`: `https://openawn.goodflows.ai` (the web app, on Cloudflare).
   - `/openawn/env/API_URL`: `https://openawn.goodflows.ai/api`. Browsers reach the API through
     the web app, so the sign-in cookie belongs to the web app's address.
   - `/openawn/env/LLM_API_KEY`, `/openawn/env/RESEND_API_KEY`: **SecureString**, typed in yourself;
     `/openawn/env/EMAIL_FROM`: the sender address for sign-in links and lead emails.
   - Any later setting: `/openawn/env/<NAME>`. The name after `env/` becomes the variable name.
4. **Server role** (IAM → Roles → Create role → AWS service, EC2): name `openawn-server`.
   Attach `AmazonSSMManagedInstanceCore` (browser shell without SSH), then add this inline policy
   (put in the account ID and the secret ARN):

   ```json
   {
     "Version": "2012-10-17",
     "Statement": [
       {
         "Effect": "Allow",
         "Action": ["ssm:GetParameter", "ssm:GetParametersByPath"],
         "Resource": "arn:aws:ssm:ap-south-1:ACCOUNT_ID:parameter/openawn/*"
       },
       {
         "Effect": "Allow",
         "Action": "secretsmanager:GetSecretValue",
         "Resource": "RDS_SECRET_ARN"
       }
     ]
   }
   ```
5. **GitHub image**: after the first deploy run publishes it, open GitHub → GoodFlowsAI →
   Packages → `openawn-api` → Package settings → Change visibility → **Public**, so the server
   can pull it without a token. The code is public already.
6. **Server** (EC2 → Launch instance): name `openawn-server`, Ubuntu Server 24.04 LTS (64-bit Arm),
   `t4g.small`, no key pair, security group `openawn-server`, 20 GB gp3.
   Advanced details: IAM instance profile `openawn-server`, metadata version **V2 only**, and paste
   [`server/user-data.sh`](server/user-data.sh) into User data (set `DOMAIN` first).
7. **Address**: EC2 → Elastic IPs → Allocate, then Associate it with `openawn-server`.
8. **DNS** (Cloudflare → goodflows.ai → DNS): an `A` record for `api` → the Elastic IP,
   proxy **off** (DNS only), so Caddy can get its certificate.
9. **GitHub variable**: Settings → Secrets and variables → Actions → Variables:
   `OPENAWN_URL` = `https://api.goodflows.ai`. The deploy run then checks the live `/health`.

## Day to day

Open a shell on the server: EC2 → `openawn-server` → Connect → Session Manager. Then:

| Task | Command |
| --- | --- |
| See deploys | `sudo journalctl -u openawn-update -n 50` |
| App logs | `cd /opt/openawn && sudo docker compose logs api --tail 100` (or `worker`) |
| Apply a changed setting now | `sudo /opt/openawn/update.sh --force` |
| Refresh the server files | `curl -fsSL https://raw.githubusercontent.com/GoodFlowsAI/openawn/main/infra/aws/server/install.sh \| sudo DOMAIN=api.goodflows.ai bash` |
| Roll back | In `/opt/openawn/.env` set `IMAGE=ghcr.io/goodflowsai/openawn-api:sha-<commit>`, then `sudo /opt/openawn/update.sh --force` |

Set `IMAGE` back to `...:main` to follow `main` again.

## Credits and limits

- The account is on the AWS free plan: $120 of credit (as of 2026-12-29), and the plan ends on
  **2027-06-29** or when the credit runs out. Upgrade to the paid plan before then, or AWS pauses
  the account (data kept 90 days). Remaining credit carries over on upgrade.
- A budget `openawn-monthly` emails the account owner at 85% and 100% of $35 a month.
