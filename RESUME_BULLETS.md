# Resume bullets — SupportFlow AI

> **Verification:** Local acceptance and independent source review passed. This is a portfolio demo, not production certification. See the verification record for exact results and remote CI status.

Use these as **project** bullets, not employment claims. Choose only the ones you can explain from the code and demonstrate. No customer adoption, production deployment, throughput, latency, time savings or revenue metric is established. Remote CI success is established for the exact tested commit recorded in `docs/verification.md`.

## Concise project entry

**SupportFlow AI — Customer-support workflow portfolio project**
Python 3.11, FastAPI, SQLAlchemy, Alembic, PostgreSQL, React, TypeScript, Tailwind, scikit-learn, Docker, Playwright

- Built a role-scoped support workspace with customer conversations, staff assignment/status workflows, internal notes, administrator knowledge editing, and API-backed analytics in FastAPI and React/TypeScript.
- Implemented ticket optimistic concurrency with SQLAlchemy versioned writes and HTTP 409 conflicts, transactional audit events, and a persisted AI-draft approval flow that rejects stale or repeated sends.
- Trained a TF-IDF/logistic-regression baseline on **48 hand-authored synthetic scenarios**, evaluated on **16 group-disjoint synthetic holdout scenarios**, with recorded **0.9375 accuracy and 0.9365 macro F1**; results are not a real-world benchmark.
- Packaged PostgreSQL, backend migrations and nginx-served frontend with Docker Compose healthchecks; verified **five local Chromium journeys** against real application APIs in a clean checkout/fresh Docker database, covering customer, agent, administrator/KB/analytics, mobile navigation and ticket-workspace isolation.

The rounded macro F1 above corresponds to `0.9365079365079365` in `artifacts/model_metrics.json`. Keep “synthetic” and the split sizes wherever that result appears.

## Alternative emphasis (avoid using every bullet)

### Backend / SQL

- Designed a six-table relational workflow schema with Alembic migrations, indexed ticket access paths, customer ownership checks, and atomic message/ticket/audit writes.
- Added PostgreSQL draft row locking and ticket compare-and-swap updates, with regression cases for overlapping approvals and ticket updates.
- Implemented Argon2 password hashing, expiring issuer-validated JWTs, request-time database role checks, and customer/internal-note isolation.

### Frontend

- Developed a responsive React/TypeScript support inbox and ticket workspace with scoped navigation, searchable/paginated tickets, staff workflow controls, and explicit loading/error/empty states.
- Connected Recharts dashboards and UTC date-filtered analytics to backend ticket aggregates, displaying missing measurements without invented values.

### ML / GenAI integration

- Implemented lexical KB retrieval and persisted source snapshots for review-first reply drafts, with an explicitly simulated offline provider and a modular optional Ollama adapter.
- Separated read-only category suggestions from versioned staff application, displaying uncalibrated confidence and a configurable-in-code review heuristic below 0.65.

### Engineering / verification

- Authored a GitHub Actions acceptance workflow for PostgreSQL and SQLite regressions, frontend typecheck/build, migration/seed checks and real-browser journeys; verified remotely on Ubuntu 24.04 for commit `a8283e1` (run `45930070457`).
- Built a key-free local demo with idempotent, explicitly invoked fictional seeding and reproducible grouped synthetic-model evaluation.

## Current audit evidence

The local audited executable commit `6eb8ca7` passed **38 PostgreSQL tests**, **34 SQLite tests with four PostgreSQL-only skips**, and **five real-browser journeys**. The clean checkout fetched this locally reviewed commit after cloning the published baseline; GitHub synchronization was initially blocked by a hanging credential helper, then succeeded to main at `2c0c519`; the new CI result is pending. Earlier remote CI success for `a8283e1` is historical, not a green run of this audit. Use [actual audit results](docs/ACTUAL_RESULTS.md) for the exact boundary.

## Evidence and wording guardrails

| Claim | Evidence / qualification |
|---|---|
| Role-scoped workflows | `backend/security.py`, `tickets.py`, `workflow.py`, `operations.py`; frontend route visibility is not the authorization mechanism |
| Optimistic concurrency | `Ticket.__mapper_args__`, version request checks, `StaleDataError` handling; PostgreSQL regression cases in `tests/test_concurrency.py` |
| Human-reviewed drafts | `backend/ai.py`, persisted `Draft`; immutable through exposed API, not database-enforced immutable storage |
| Model result | `artifacts/model_metrics.json`, `backend/ml.py`, `data/README.md`; tiny synthetic-only holdout, not production accuracy |
| Five audit browser journeys | Four standard journeys plus ticket-identity regression; `artifacts/audit/execution.json` and `docs/ACTUAL_RESULTS.md`; no mocked API |
| Deployment packaging | `compose.yaml`, Dockerfiles and healthchecks; local container startup, not a public production deployment |
| Provider adapter | `backend/providers.py`; demo is simulated; live Ollama model execution unverified |

Do **not** claim:

- “Reduced response time by X%,” “saved Y hours,” or “improved satisfaction”: no baseline/user study exists.
- “94% accurate on customer tickets”: the holdout is 16 synthetic scenarios only.
- “Production-ready secure multi-tenant platform”: no tenant isolation or full operational/security hardening.
- “Autonomous AI customer service” or “LLM fine-tuning”: no automatic send/tools, and classifier is logistic regression.
- “Deployed to AWS/Azure,” “serves thousands,” or “live Ollama verified”: not established. Qualify CI success with the exact tested commit/run rather than claiming every future commit is green.
- “Full ticket CRUD” if interpreted as deletion: create/read/update exist; delete does not.
- “Built a vector database RAG system”: retrieval is TF-IDF/cosine over the current SQL KB, not embeddings.
- “Tamper-proof audit trail” or “prompt-injection-proof”: neither is guaranteed.

For interviews, explain what you personally implemented/reviewed and disclose assisted development when relevant. See [INTERVIEW_GUIDE.md](INTERVIEW_GUIDE.md) for technical discussion and limitations.
