# SupportFlow AI

## Latest engineering audit

See [AUDIT_REPORT.md](AUDIT_REPORT.md) for the current findings and dispositions, [actual audit results](docs/ACTUAL_RESULTS.md), [verified features](docs/VERIFIED_FEATURES.md), and [known limitations](docs/KNOWN_LIMITATIONS.md). Learning material: [32 answered interview questions](docs/INTERVIEW_QUESTIONS.md), [two-minute demonstration](docs/DEMO_2_MINUTES.md), and [beginner component guide](docs/BEGINNER_GUIDE.md). Earlier release/CI checkpoints below remain historical evidence, not automatic verification of later changes.

> **Verification:** Local acceptance and independent source review passed. This is a portfolio demo, not production certification. See the verification record for exact results and remote CI status.

A local-first portfolio support workspace: customers open conversations; staff manage ownership and status, review category suggestions, retrieve knowledge, and explicitly approve reply drafts. Administrators manage knowledge articles, roles, and audit visibility.

**Scope:** runnable demonstration, not a production support service. All bundled records are fictional. The default AI provider produces **simulated template replies**, not LLM output. Ollama integration exists, but a live model run has not been verified. There are no measured customer-productivity, latency, scale, or business-impact claims.

## Implemented

- FastAPI, SQLAlchemy 2 and Alembic; PostgreSQL primary storage, opt-in SQLite for local exploration/tests.
- Argon2 password hashes, two-hour HS256 JWTs, server-side customer/agent/admin authorization, customer ownership checks, and staff-only internal notes.
- Ticket creation, scoped listing/detail, updates, assignment/unassignment, conversations, status transitions, timestamps and transactional audit events. **No hard-delete endpoint.**
- Search over title/description; filters, sorting and offset pagination; versioned writes with database optimistic concurrency and HTTP 409 conflicts.
- TF-IDF + logistic regression category suggestions; uncalibrated confidence and a review flag below 0.65. Applying a suggestion is a separate staff action.
- TF-IDF/cosine knowledge retrieval, persisted draft/source snapshots, explicit approval, stale-draft rejection, and labeled simulated fallback on provider failure.
- React 19 + TypeScript + Tailwind UI: inbox, ticket detail, staff workflow, KB browsing, admin KB editing, dashboard, date-filtered analytics, role administration and audit pagination. Recharts renders API-derived charts; demo analytics describe synthetic records.
- Docker Compose healthchecks, migrations on backend container start, explicit seed command, pinned Python dependencies and npm lockfile, regression tests and real-browser Playwright journeys.

## Quick start: Docker (recommended)

Clone first with `git clone https://github.com/Pranitha94/SupportFlow_AI.git`, then `cd SupportFlow_AI`. Run the following commands from that repository root with Docker Desktop/Engine running and Compose v2 supporting `--wait`. No host Python, Node, API key or GPU is needed for the default demo.

```sh
docker compose up --build -d --wait --wait-timeout 180
docker compose exec -T backend python -m backend.seed
docker compose ps
```

These commands also work in Windows PowerShell. Container startup runs `python -m alembic upgrade head` **before** Uvicorn; seeding is not automatic. Start the complete stack before invoking seed.

| Surface | Local address |
|---|---|
| Application | `http://127.0.0.1:5173` |
| Backend | `http://127.0.0.1:8010` |
| OpenAPI UI / schema | `http://127.0.0.1:8010/docs` / `http://127.0.0.1:8010/openapi.json` |
| Database health | `http://127.0.0.1:8010/api/health` |
| PostgreSQL host connection | `127.0.0.1:5433`, DB/user `supportflow`, local password `local_only` |

Compose binds published ports to loopback. `SUPPORTFLOW_API_PORT` changes only the backend's published port; nginx still reaches `backend:8000`. Example POSIX: `SUPPORTFLOW_API_PORT=8011 docker compose up -d --wait`; PowerShell: `$env:SUPPORTFLOW_API_PORT='8011'` before the Compose command.

```sh
docker compose logs --tail 100 backend frontend
docker compose down
```

Normal shutdown retains PostgreSQL's named `pgdata` volume. `docker compose down -v` **irreversibly removes this demo database**; use it only for an intentional local reset, then start and seed again. Backend model artifacts are not volume-mounted and are retrained on demand after container recreation.

### Fictional local accounts

All share password **`LocalDemo!123`**, only for a loopback demo:

| Email | Seed role |
|---|---|
| `customer@example.test` | customer; owns seeded tickets |
| `other@example.test` | customer; no seeded tickets |
| `agent@example.test` | agent |
| `admin@example.test` | admin |

Seed creates missing users/articles/tickets without resetting existing modifications. It is idempotent by email/article title/ticket title, not a reset or synchronization tool. It requires `DEMO_MODE=true` and initially creates four users, four KB articles and sixteen tickets. KB advice refers to features of a fictional supported product; it does not mean this app implements password reset, billing or refunds.

## Local development

Use **Python 3.11**, Node 22 (the Docker/CI baseline), npm and a virtual environment. Bind pip to the selected interpreter, rather than relying on a system `pip`. Run from the repository root so `.env`, Alembic and local SQLite paths resolve consistently. Do not run local Vite/backend on ports already occupied by the full Compose stack.

### Windows PowerShell

```powershell
Set-Location D:\Hermes\Pranitha_projects\SupportFlow_AI
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.lock
Copy-Item .env.example .env
# Run PostgreSQL only (or use an existing compatible PostgreSQL instance).
docker compose up -d db --wait
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m backend.seed
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8010 --reload --no-proxy-headers --no-access-log
```

In a second PowerShell terminal at the root:

```powershell
npm.cmd ci --prefix frontend
npm.cmd --prefix frontend run dev
```

No PowerShell virtualenv activation is required. For Git Bash on Windows use `.venv/Scripts/python.exe` and `cp .env.example .env`, with POSIX-style environment assignments below.

### POSIX shell

```sh
cd /path/to/SupportFlow_AI
python3.11 -m venv .venv
.venv/bin/python -m pip install -r requirements.lock
cp .env.example .env
docker compose up -d db --wait
.venv/bin/python -m alembic upgrade head
.venv/bin/python -m backend.seed
.venv/bin/python -m uvicorn backend.main:app --host 127.0.0.1 --port 8010 --reload --no-proxy-headers --no-access-log
```

In another terminal:

```sh
npm ci --prefix frontend
npm --prefix frontend run dev
```

The Vite dev server proxies `/api` to `127.0.0.1:8010`. Keep that port unless deliberately updating the dev proxy. Docker instead serves the compiled SPA through nginx and proxies `/api` internally. Direct cross-origin frontend calls are not the configured design; no permissive CORS middleware is installed.

### SQLite without Docker

After installing dependencies and copying `.env`, set these variables in **every backend/migration/seed terminal**, then run the same migration, seed and Uvicorn commands, omitting `docker compose up ...`:

```sh
export DEMO_MODE=true
export DATABASE_URL=sqlite:///./supportflow.db
```

PowerShell equivalent:

```powershell
$env:DEMO_MODE='true'
$env:DATABASE_URL='sqlite:///./supportflow.db'
```

SQLite is a convenience, not proof of PostgreSQL locking behavior. PostgreSQL-specific concurrency tests skip on SQLite. SQLite foreign keys are enabled on every application connection and covered by an orphan-record regression. Never use `test.db` as your app database: the test fixture destroys its tables.

## Configuration

`backend/config.py` reads environment variables and root `.env`; environment values take precedence. Copy `.env.example` for host development. Compose explicitly supplies demo mode and its internal database URL; adding arbitrary keys to `.env` does **not** forward them to containers.

| Setting | Behavior/default |
|---|---|
| `DATABASE_URL` | PostgreSQL SQLAlchemy URL; host default points to port 5433 |
| `DEMO_MODE` | Code default false; sample/Compose enable true |
| `JWT_SECRET` | Required outside demo; demo can supply a fixed local fallback |
| `JWT_ISSUER` | `supportflow` |
| `AI_PROVIDER` | `demo`; exact `ollama` selects Ollama, other strings currently select demo |
| `OLLAMA_URL` | `http://localhost:11434` |
| `OLLAMA_MODEL` | `llama3.2` |

Non-demo settings reject a JWT secret shorter than 32 characters, one beginning `local-`, or a database URL containing `local_only`. This is a startup safeguard, **not** comprehensive production security validation. Never reuse published demo passwords or secrets. Generate and manage real secrets outside version control.

Ollama is optional: run/install a model independently, set `AI_PROVIDER=ollama`, `OLLAMA_URL` and `OLLAMA_MODEL` for the backend process, and restart it. The provider uses synchronous `/api/chat` with a 15-second timeout. No live Ollama model is included or verified. Inside Docker, `localhost` means the backend container; host networking/reachability and explicit environment forwarding require your own Compose customization. Failures return a clearly labeled `demo-fallback`, not a claim of successful model generation.

## ML data and results

`data/synthetic_scenarios.json` contains 64 hand-authored fictional English scenarios, 16 per category, each with a unique independent group. No scraped or customer data and no template-substitution generator are used. The first fold of seeded `StratifiedGroupKFold(n_splits=4, shuffle=True, random_state=42)` creates a **48-train / 16-holdout** split; TF-IDF is fitted only on training text.

The recorded artifact reports **0.9375 accuracy** and **0.9365079365079365 macro F1**. These are a small synthetic-only benchmark, not real-world generalization or a cross-validation average. See [dataset details](data/README.md) and `artifacts/model_metrics.json` for provenance, groups, per-class metrics and confusion matrix.

To deliberately regenerate local model/metrics artifacts:

```sh
# Windows: .venv/Scripts/python.exe -m backend.ml
.venv/bin/python -m backend.ml
# Docker alternative:
docker compose exec -T backend python -m backend.ml
```

Training also happens on demand when model or metrics files are missing. Joblib is loaded only from the fixed local artifact path; **never replace it with untrusted downloaded/uploaded files**.

## Verification and development commands

See [verification record](docs/verification.md) and `artifacts/verification.json` for executed commands, outcomes and historical failures. Final local acceptance passed **32 PostgreSQL tests**, **28 SQLite tests with 4 PostgreSQL-only skips**, a production frontend build, and **four Chromium journeys against the rebuilt Docker application**, with no mocked API. Independent corrective source review passed. **GitHub Actions acceptance also passed on Ubuntu 24.04 for commit `a8283e1ce94d8c11f0fa6f8b1059d11997400046` (run `45930070457`)**, including the full Compose stack, migrations/seed, both database suites, frontend build and four browser journeys. See `artifacts/github_ci.json` for exact job/step evidence. Live Ollama, load testing and production deployment remain unverified.

Commands below are for deliberate local verification, not a claim that executing documentation ran them. Tests drop/recreate tables; never point them at a demo/production DB.

```sh
# Default: disposable root ./test.db; PostgreSQL-only concurrency cases skip.
.venv/bin/python -m pytest -q
npm --prefix frontend run typecheck
npm --prefix frontend run build
# Running, seeded demo stack required; this creates demo records/screenshots.
.venv/bin/python -m playwright install chromium
.venv/bin/python e2e/journey.py
```

Windows uses `.venv/Scripts/python.exe` and `npm.cmd`. `APP_URL` overrides the Playwright default `http://127.0.0.1:5173`. For PostgreSQL use a **dedicated database ending `_test`** (e.g. `supportflow_test`), then set `TEST_DATABASE_URL` accordingly. The workflow separately tests migrations and seed, since pytest fixtures use ORM metadata rather than applying migrations. Browser journeys intentionally mutate the demo database; they are not read-only health checks.

## Security and limitations

- Backend authorization is authoritative; hidden UI links are convenience only. Foreign customer ticket IDs return 404; internal notes and ticket audits are omitted for customers.
- Browser tokens live in `sessionStorage` and are JavaScript-accessible. No refresh/revocation list, email verification, password reset, MFA or external identity integration. Logout clears the local token, not an issued JWT on the server.
- Rate limiting is process-local: 15 requests per client IP/path per rolling minute on register/login/classify/draft, not distributed protection. nginx overwrites identity headers; the backend accepts a single `X-Real-IP` only from the fixed trusted nginx peer, with Uvicorn proxy rewriting disabled. Users sharing a NAT IP still share a bucket. Compose reserves `172.30.80.0/24` and nginx `172.30.80.10`; change both network and trust settings together if that subnet conflicts with your environment.
- Public health/OpenAPI endpoints, HTTP-only local deployment, no complete CSP/TLS/secret rotation/backup strategy or security audit. Non-demo mode is not a deployment certification.
- SQLAlchemy version checks protect ticket writes; PostgreSQL draft row locking and ticket versioning protect duplicate sends. Draft snapshots are immutable **through the exposed API**, not database-enforced append-only records. Audit events share write transactions but are not tamper-proof.
- SLA deadlines use elapsed hours at creation (urgent 4/high 8/medium 24/low 48), not business hours; priority changes do not recalculate deadlines. Seed records deliberately use illustrative 24-hour deadlines.
- Analytics load matching tickets into Python memory; inbox uses offset pagination and substring search. No load/latency targets, background queues, scheduled SLA escalation, automatic routing, email delivery, attachments, webhooks, hard deletion, tenant isolation or production observability platform.
- Retrieval is lexical over all current KB articles, not embeddings/vector DB. Prompt instructions reduce risk but cannot guarantee hallucination/prompt-injection prevention. Humans must inspect sources and every draft. No automatic actions/refunds/account changes.
- Knowledge edits do not invalidate an already-created draft: approval uses its stored snapshot and ticket version. Ticket edits/messages invalidate old drafts. The UI has no draft-history browser or editable AI draft; compose a manual reply instead.

## Project map and further reading

| Path | Responsibility |
|---|---|
| `backend/` | auth/security, ticket/workflow, operations/analytics, AI providers, ML, seed |
| `frontend/src/` | routes/layout, inbox/detail/workflow, copilot, charts, KB/admin, typed API |
| `migrations/` | foundation schema/indexes and persisted drafts |
| `data/` / `artifacts/` | fictional source scenarios / model, metrics and execution evidence |
| `tests/`, `e2e/` | API/ML/security/concurrency regression and real browser journeys |
| `.github/workflows/ci.yml` | configured PostgreSQL/SQLite/build/browser acceptance workflow |

- [Architecture and relational model](docs/architecture.md)
- [API reference](docs/API.md)
- [Demo walkthrough](docs/demo.md)
- [Interview guide](INTERVIEW_GUIDE.md)
- [Truthful resume bullets](RESUME_BULLETS.md)

### Captured application views

Screenshots are local Playwright artifacts, not hosted deployment claims.

![Support inbox](artifacts/screenshots/inbox.png)
![Staff draft review](artifacts/screenshots/agent-ai-review.png)
![Analytics overview](artifacts/screenshots/dashboard.png)
