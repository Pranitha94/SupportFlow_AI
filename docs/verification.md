# Execution and verification

**Historical release record.** The later independent engineering audit and its exact revision/results are in [AUDIT_REPORT.md](../AUDIT_REPORT.md) and [ACTUAL_RESULTS.md](ACTUAL_RESULTS.md). Do not substitute these earlier counts or CI SHAs for acceptance of later code.

## Current local acceptance checkpoint

Verified on Windows 11 using the project Python 3.11 virtual environment, Docker Desktop, PostgreSQL 17, and Chromium. Baseline unavailable: this was a new repository. The implementation was built incrementally; `artifacts/verification.json` retains actual RED/GREEN commands and historical failed attempts as well as passing commands. Old failures are not represented as current passes.

| Gate | Actual result |
|---|---|
| `docker compose up --build -d --wait --wait-timeout 180` | Exit 0; backend, frontend and PostgreSQL healthy |
| `.venv/Scripts/python.exe -m pytest -q` with default SQLite test DB | **28 passed, 4 skipped**; skips are PostgreSQL-only overlapping request tests |
| Same suite with `TEST_DATABASE_URL` pointing to dedicated PostgreSQL acceptance database | **32 passed**, including overlapping ticket updates, draft approvals and both assignment/demotion orderings |
| Alembic on a fresh PostgreSQL acceptance database | Upgrade head, explicit seed twice, downgrade base, upgrade head all exited 0 |
| `npm.cmd --prefix frontend run build` | Exit 0; includes TypeScript `tsc --noEmit` and Vite production build |
| `.venv/Scripts/python.exe e2e/journey.py` | **4 journeys passed**, real Chromium against the Docker application, no mocked APIs |
| `GET http://127.0.0.1:5173/api/health` | `{"status":"ok","database":"postgresql"}` |

The frontend build emits a nonfatal warning: the main JavaScript chunk is approximately 681 kB minified / 197 kB gzip. This is not a measured runtime performance claim.

## What the browser journeys exercise

1. Customer login, create a billing ticket, public reply, role-specific controls and logout.
2. Agent assignment/status workflow, private note, classification, simulated KB-grounded draft and explicit approval; customer re-login verifies the internal note is hidden and the approved reply is visible.
3. Administrator knowledge article creation/editing, dashboard API data, analytics date filtering and chart series toggle, role updates and audit log.
4. Mobile account registration, empty inbox, responsive navigation, customer route visibility and knowledge search; checks horizontal viewport overflow.

Actual screenshots are under `artifacts/screenshots/`. They contain only fictional demo data. Journey reruns intentionally add synthetic tickets/articles/accounts to the local demo database; screenshot totals are therefore not fixed benchmark numbers.

## PostgreSQL test isolation and exact context

The fixtures drop and recreate application tables. Never point them at a demo or production database. They reject PostgreSQL names without `_test` and reject arbitrary SQLite files before importing the application database.

The final parent-run acceptance used a newly created `supportflow_acceptance_test` database on the project-only PostgreSQL container:

```bash
docker compose exec -T db createdb -U supportflow supportflow_acceptance_test
export DATABASE_URL='postgresql+psycopg://supportflow:local_only@127.0.0.1:5433/supportflow_acceptance_test'
export DEMO_MODE=true
.venv/Scripts/python.exe -m alembic upgrade head
.venv/Scripts/python.exe -m backend.seed
.venv/Scripts/python.exe -m backend.seed
.venv/Scripts/python.exe -m alembic downgrade base
.venv/Scripts/python.exe -m alembic upgrade head
TEST_DATABASE_URL="$DATABASE_URL" .venv/Scripts/python.exe -m pytest -q
```

All passwords above are deliberately published, local-only demo credentials. To repeat the migration verification, use another newly created `_test` database. Pytest removes application tables but not Alembic's version bookkeeping; running `upgrade head` immediately after destructive fixtures in the same database is not a fresh migration test.

## Failures investigated and resolved

- Historical Playwright installation/server-start failures are preserved in the execution log, not hidden.
- Frontend Docker health initially probed `localhost` while nginx listened on IPv4; the health probe uses `127.0.0.1` and Compose now reaches healthy.
- Repeated browser runs exposed an ambiguous global knowledge-text locator when multiple synthetic guides already existed. The journey now edits/asserts against the uniquely named article it created; the complete journey then passed against the populated database.
- A migration/seed attempt on an old test database failed because prior destructive fixtures had removed application tables while retaining `alembic_version`. Repeating upgrade/seed/downgrade on a genuinely fresh acceptance database succeeded. No demo tables were dropped.
- Stopword-only KB/ticket content previously caused TF-IDF retrieval to fail. A recorded failing regression drove the guard; AI tests pass.
- Follow-up regressions now cover the inclusive maximum analytics end date, simultaneous ML initialization and safe artifact reads/publication, spoof-resistant proxy identity, and assignment/demotion races in both orderings. The updated Compose network was recreated without deleting `pgdata`; all services rebuilt and became healthy, then all four browser journeys passed again.
- A deployed-proxy probe used two disposable Docker clients: client A sent spoofed identity headers on sixteen invalid logins and received fifteen 401 responses followed by 429; client B still logged in successfully (200). This exercises the actual nginx/backend chain rather than only an ASGI test double. IP-based limits still group users sharing a NAT address.

## ML evidence

`artifacts/model_metrics.json` contains the actual deterministic evaluation: 48 training scenarios, 16 holdout scenarios, accuracy **0.9375**, macro F1 **0.9365079365079365**, per-class performance and confusion matrix. The split is scenario-group-disjoint. These are **small, hand-authored synthetic-data metrics**, not production accuracy or customer outcomes. Confidence is not calibrated; low confidence triggers manual review. Model artifacts are generated locally and ignored by Git.

## GitHub publication and remote acceptance

The implementation was published to `Pranitha94/SupportFlow_AI` on `main`; the remote ref was read back and matched the local commit. The first remote run (`45929176756`, commit `a632b8c`) failed during browser installation because `ubuntu-latest` selected Ubuntu 26.04, unsupported by the pinned Playwright 1.51.0 package. No application gate from that failed run is counted as passed.

The reviewed CI-only correction pins `ubuntu-24.04` without removing or weakening any acceptance step. **Run `45930070457` completed successfully for commit `a8283e1ce94d8c11f0fa6f8b1059d11997400046` on November 27, 2026.** Both workflow-run and individual job/step conclusions were read from GitHub's API, and the actual job log confirmed:

- PostgreSQL: **32 passed**.
- SQLite: **28 passed, 4 skipped** (PostgreSQL concurrency-only tests).
- Full Docker Compose build/start and explicit fictional seed: passed.
- Dedicated PostgreSQL upgrade, seed twice, downgrade and upgrade: passed.
- Frontend TypeScript and production build: passed.
- Chromium: **4 journeys passed**, real APIs with no mocked backend.

`artifacts/github_ci.json` records the exact tested SHA, run URL and all step conclusions, preserving the failed initial attempt as historical evidence. A subsequent documentation/evidence-only commit may use `[skip ci]` to avoid rerunning unchanged application gates; CI success belongs to the exact tested implementation SHA above, not automatically to that later documentation commit.

## Boundaries and outstanding external checks

- Live Ollama inference has **not** been verified. Demo drafts are explicitly simulated; provider timeout/failure fallback is tested with a controlled failure.
- Independent corrective source review passed with no remaining security or logic blockers. Initial review covered all 72 captured source/configuration files; corrective review covered all 13 changed files and verified 59 unchanged hashes. Parent integration reran 32 PostgreSQL tests, 28 SQLite tests (4 PostgreSQL-only skips), rebuilt Compose and all 4 browser journeys. GitHub publication/remote CI status is recorded separately; a generated workflow alone is not evidence of a successful remote run.
- This is a local portfolio demo, not an internet-hardened hosted service. No cloud deployment, throughput/load benchmark, production users or business results are claimed.
- Rate limits are process-local, JWTs last two hours without refresh/revocation, analytics aggregates are computed in application memory, and demo database credentials must never be used for public deployment. See the interview guide for tradeoffs.
