# SupportFlow AI: beginner guide

SupportFlow is a local portfolio application for handling fictional support requests. A customer opens a ticket, an agent investigates and replies, and an administrator manages knowledge and access. It is not an employment project, a production service, or proof of customer time savings. The default reply provider is a visibly simulated template. Optional Ollama code exists; a live model run is unverified.

Use [setup instructions](../README.md) to run it and the [two-minute demo](DEMO_2_MINUTES.md) to present it. This guide explains the implementation rather than reporting fresh test results.

## 1. The whole system in one picture

```text
Browser: React screens and TypeScript
    -> relative /api request, with a bearer token after login
Vite proxy (development) OR nginx (Docker)
    -> FastAPI routes and permission checks
SQLAlchemy session -> PostgreSQL tables
    -> JSON response -> React renders the result

Staff AI request -> category classifier OR knowledge retrieval + reply provider
Draft generation -> saved draft -> human approval -> public conversation message
```

A frontend is the part running in the browser. A backend receives requests, enforces rules and talks to storage. An API is their agreed request/response interface. A proxy forwards requests so the browser can use the same origin for screens and API calls. A database keeps records when a page closes.

This is a modular monolith: several Python modules run as one backend application. That keeps transactions and local setup simple. It is not a set of independently deployed microservices.

## 2. Browser screens, state and transport

| Component and concrete file | What it does | Example and tradeoff |
|---|---|---|
| Startup and routing: `frontend/src/main.tsx`, `App.tsx` | Mount React, restore the signed-in user with `/auth/me`, choose screens by URL and role. | `/tickets/:id` opens ticket detail. Hiding `/admin` helps navigation but cannot authorize an API request. |
| Layout and styling: `Layout.tsx`, `styles.css`, `staff.css`, `monitor.css`, `tailwind.config.js` | Shared navigation, responsive layout and visual styling. | A narrow viewport gets mobile navigation. Responsive CSS and a browser check do not prove support for every phone or assistive technology. |
| Login and creation: `Auth.tsx`, `NewTicket.tsx` | Collect credentials or ticket fields, submit them and show failures. | A customer submits a fictional invoice question. Browser validation improves feedback; the backend must validate again. |
| Inbox: `Inbox.tsx` | Search, filter, sort and page API ticket results. | Search matches title/description, not messages. Offset pagination is simple but less suitable for large changing queues. |
| Conversation: `TicketDetail.tsx` | Load one ticket and display messages; submit public replies or staff notes. | A customer sees public replies, not internal notes. Writes reload data; there is no live push between browsers. |
| Staff controls: `StaffWorkflow.tsx` | Assignment, priority, category and allowed status changes. | Assign an agent and move open to in_progress. Available controls are convenience; server rules still decide. |
| Copilot: `AIAssistant.tsx` | Separate classify, apply category, generate and approve actions. | A suggestion does not change the category until Apply category. Ticket/version changes clear the displayed draft. |
| Knowledge/admin: `Knowledge.tsx`, `Admin.tsx` | Browse/filter articles; admins edit articles, change roles and page through audits. | Customers can read KB articles but cannot edit them. This is one shared workspace, not tenant-specific knowledge. |
| Charts: `Analytics.tsx`, `Charts.tsx` | Fetch aggregates and render Recharts views and date filters. | Null response-time averages mean no observations, not zero time. These are calculations over fictional records. |
| Shared pieces: `components.tsx`, `types.ts`, `api.ts` | Reusable loading/error/empty states, declared data shapes and one request helper. | `send` serializes JSON; `api` adds the bearer token and extracts backend errors. TypeScript declarations do not validate runtime JSON. |

State lives in components and a keyed data-loading hook, not Redux or a global query cache. The hook avoids applying late results after cleanup; it does not cancel network requests. Search is not debounced. These choices keep a small demo understandable but cause extra requests and require explicit reloads after writes.

## 3. Backend entry point, configuration and sessions

`backend/main.py` assembles routers, exposes database health and formats handled errors. It also logs request metadata and adds request IDs. A request ID helps correlate a failure; it is not distributed tracing. Do not put secrets or real customer content in demo requests.

`backend/config.py` reads environment settings and the root `.env`. `DEMO_MODE`, `DATABASE_URL`, `JWT_SECRET` and provider settings choose local behavior. Non-demo checks reject obvious unsafe defaults; passing those checks is not production certification. Compose passes an explicit environment, so merely adding a key to `.env` does not automatically forward it into a container.

`backend/db.py` creates the SQLAlchemy engine and supplies a session per request. A session tracks reads and pending writes; a commit saves a transaction, and a rollback cancels it. Routes use synchronous SQLAlchemy, not an end-to-end async database implementation. Synchronous model/provider work can occupy a request worker; there is no background queue.

Pydantic request models, such as `CreateTicket` in `backend/tickets.py`, validate lengths and permitted values. Ownership, role and workflow checks are separate business rules. An otherwise valid JSON body can still be forbidden.

## 4. Authentication and authorization are different

Authentication asks who you are. Authorization asks what you may do.

`backend/auth.py` registers customers, verifies login and returns public user information. `backend/security.py` hashes passwords with Argon2, issues two-hour HS256 JWTs and validates required claims, issuer and expiry. A JWT is a signed bearer credential: anyone holding it can use it until it expires under this implementation. It is not encrypted ticket storage.

`current` loads the user from the database on each authenticated request. `staff` requires agent/admin; `admin` requires administrator. Role changes therefore affect the next backend request, even if an old browser menu has not refreshed. Registration cannot be used to choose admin privileges.

`frontend/src/api.ts` stores the token in tab-scoped `sessionStorage`. Reloads can restore it, but JavaScript can read it if XSS occurs. Logout removes the local token; it does not revoke an issued JWT server-side. There is no refresh flow, MFA or password-reset implementation.

Customer isolation lives in `backend/tickets.py`: `scoped` returns 404 for someone else's ticket, listing filters by customer before counting/paging, and detail omits internal messages and ticket audits. Staff access is workspace-wide, not limited to assigned tickets. UI hiding is never the security boundary.

The process-local limiter in `security.py` limits selected login/register/classify/draft paths by client IP and path. nginx overwrites identity headers; only its configured trusted transport peer can supply the accepted real IP. This does not coordinate across workers, and people behind one NAT share a bucket.

## 5. SQL tables and why they are separate

`backend/models.py` defines six related tables. A primary key identifies a row; a foreign key refers to another row.

| Table | Concrete record example | Design reason and limit |
|---|---|---|
| `users` | Fictional customer email, password hash and role. | Unique email avoids duplicate identities; no company/tenant column exists. |
| `tickets` | Invoice question, customer ID, nullable assignee, status, version and timestamps. | Current workflow state belongs in one place. It is not a complete history of every resolution cycle. |
| `messages` | Public reply or internal investigation note, with author and ticket IDs. | Many messages belong to one ticket; notes are not mixed into the original description. |
| `articles` | Current fictional billing guidance. | Admins can update guidance. It is not a versioned document repository. |
| `drafts` | Saved reply body, ticket version, provider and source snapshot. | Records what the human reviewed even if KB text changes. Snapshot JSON is text, not normalized article foreign keys. |
| `audits` | Actor, action, time and optional ticket ID. | Nullable ticket supports workspace role/KB events. Rows are not tamper-proof against privileged DB access. |

Alembic migrations in `migrations/versions/001_foundation.py` and `002_drafts.py` create/evolve the schema. The foundation migration adds customer and status/creation-time ticket indexes. Indexes help suitable lookups but do not make arbitrary substring searches fast. Roles/categories/statuses are application-validated strings, not database enum/check constraints.

PostgreSQL is the primary database. SQLite is an explicit local convenience, not an automatic fallback when PostgreSQL fails. SQLite does not reproduce PostgreSQL row locks, and the app does not explicitly enable SQLite foreign-key enforcement. Use PostgreSQL for concurrency verification.

## 6. Trace a real ticket write

1. In `NewTicket.tsx`, a signed-in customer supplies title, description, category and priority.
2. `api.ts` posts JSON to `/api/tickets` through Vite/nginx.
3. FastAPI validates `CreateTicket` and resolves the current user.
4. `tickets.create` uses that user's ID as customer, calculates an elapsed-hour SLA deadline and inserts a ticket.
5. It adds `ticket.created` to the same session and commits ticket plus audit together.
6. The response supplies the stored record; the UI opens its conversation.

SLA means a target deadline here, not a promise of staffing. Urgent/high/medium/low creation deadlines use 4/8/24/48 elapsed hours. Priority edits do not recalculate them; there is no business-hours calendar or escalation scheduler. Seeded deadlines are illustrative.

`backend/workflow.py` defines the status graph:

```text
open -> in_progress -> pending -> in_progress
in_progress or pending -> resolved
resolved -> in_progress OR closed
closed -> no next status
```

Closing is not deletion. Closed tickets reject new messages/drafts, though other permitted field edits are not globally frozen. There is no delete endpoint.

### Two agents edit at once

A ticket has a `version`. A client sends the version it read when patching, replying or approving. `check_version` provides a helpful early conflict, but the stronger guard is `Ticket.__mapper_args__`: SQLAlchemy updates only if the old database version still matches. A losing concurrent write raises `StaleDataError`; `tickets.commit` rolls back and returns HTTP 409.

Example: both agents read version N; one saves, so the other's N is stale. Refresh and inspect the winning change before retrying. Never invent a new version to force an overwrite. Message writes also update the parent ticket and participate in versioning. Related audit rows roll back with a failed write; transactional does not mean cryptographically tamper-evident.

## 7. Category ML is not reply generation

`backend/ml.py` reads `data/synthetic_scenarios.json`. TF-IDF converts words and word pairs into weighted numeric features; logistic regression learns category boundaries. Categories are account, billing, general and technical. This is a CPU baseline, not an LLM or fine-tuning.

The data contains 64 hand-authored fictional scenarios. The first seeded grouped fold uses 48 for training and 16 for holdout evaluation. TF-IDF fits training text only. The recorded `artifacts/model_metrics.json` reports accuracy 0.9375 and macro F1 0.9365079365079365. These describe one tiny synthetic holdout, not customer-ticket performance or a four-fold average. Seed tickets reuse scenario text, so showing a good UI prediction is not independent evaluation.

`/classify` returns a category, uncalibrated confidence and a review flag below the hand-set 0.65 threshold. It does not change a ticket. Apply category is a separate versioned staff PATCH. Even high confidence needs review.

Trusted local `classifier.joblib` and metrics files are generated when missing. Thread and OS file locks coordinate access, and staged files are replaced individually; the pair is not crash-transactional. Never load an untrusted joblib replacement: deserialization can execute code. See [data details](../data/README.md).

## 8. Knowledge retrieval, providers and approval

`backend/ai.py` loads current articles, builds a separate TF-IDF representation of article title/content plus the ticket query, and ranks cosine similarity. It selects up to three articles above 0.04. This is lexical word overlap, not embeddings or a vector database. Its context is the ticket title/description, not full message history. Loading all articles is reasonable for a tiny KB but not a measured scaling solution.

`backend/providers.py` separates two implementations:

- `DemoProvider` puts top-article text into a template, or asks for clarification without relevant guidance. It is simulated, not model inference.
- `OllamaProvider` makes a synchronous local HTTP chat request with a 15-second timeout and plain-text output validation. Live execution is unverified. Failure becomes an explicitly labeled simulated `demo-fallback`.

Draft creation persists body, original ticket version, source text, provider, warning and simulation flag. It sends nothing to the customer. `AIAssistant.tsx` displays the warning and sources, then offers Approve & send.

Approval accepts only a version, not replacement body/source text. `ai.approve` locks the draft row on PostgreSQL, checks ticket/draft versions and approval state, adds the stored body as a public message, marks approved and commits the writes/audits together. Repeated or stale approval returns 409. Ticket changes, including internal notes, invalidate a draft; KB edits do not invalidate its historical snapshot. Generate after workflow edits.

The draft is immutable through the exposed API, not through a database integrity ledger. The panel cannot edit it; use a manual reply for different wording. No provider executes tools, refunds, account changes or email. Human review reduces risk but does not guarantee truth or defeat all prompt injection.

## 9. Operations and analytics

`backend/operations.py` serves staff lookup, role changes, KB writes, audit pagination and analytics. Role-change rules prevent self-demotion, losing the last admin and demoting assigned staff to customer before reassignment. Assignment and role changes coordinate PostgreSQL row locks; these rules need real concurrency tests, not just button disabling.

Analytics selects a cohort by ticket creation date in UTC and calculates counts and available response/resolution durations. First public staff response sets the first-response time once; internal notes do not. Reopening clears the current resolution timestamp. SLA compliance includes resolved or already-overdue tickets; unresolved not-yet-due tickets are excluded. Workloads group by display name, so duplicate names can merge.

Rows are aggregated in Python memory. These formulas are useful for explaining SQL-backed UI, but are not a scalable warehouse or real business outcomes. Null averages should remain visibly unmeasured.

## 10. Seed, containers, tests and delivery

`backend/seed.py` explicitly populates fictional users, articles and scenario-derived tickets only in demo mode. It checks email/title before creating missing records. Running it twice is not a reset: edited roles, passwords, titles or statuses can remain changed.

`compose.yaml` runs PostgreSQL, backend and nginx-served frontend with healthchecks. Backend startup applies Alembic before Uvicorn; seed runs separately. The application is at loopback port 5173, backend 8010 and host database 5433. Docker nginx uses internal backend port 8000. Local Vite instead proxies to 8010. `frontend/nginx.conf` also supports SPA deep links. No permissive cross-origin workaround is needed.

`Dockerfile`, `frontend/Dockerfile`, `requirements.lock` and the npm lockfile describe reproducible build inputs. PostgreSQL uses the named `pgdata` volume; model files do not have a persistent Compose volume. `docker compose down` keeps the DB; adding `-v` intentionally destroys it. Loopback HTTP and public demo accounts must not be exposed as a production deployment.

| Verification component | What it checks and what it does not |
|---|---|
| `tests/test_auth.py`, `test_security.py`, `test_tickets.py`, `test_operations.py` | API rules, scoping and workflow behavior; not an independent penetration test. |
| `tests/test_ai.py`, `test_ml.py` | Draft/model behavior and safety cases; not live LLM quality or representative evaluation. |
| `tests/test_concurrency.py`, `test_database_safety.py`, `test_seed.py` | Database races, destructive-test guards and seed behavior; PostgreSQL-specific cases cannot be inferred from SQLite. |
| `e2e/journey.py` | Real browser customer/staff/admin/mobile flows; intentionally writes fictional records and screenshots. |
| `.github/workflows/ci.yml` | Automated migration/seed, database suites, frontend and browser gates. A workflow file alone is not proof any particular run passed. |

Pytest fixtures recreate tables from ORM metadata; migration checks are separate. Test databases must be disposable and satisfy the guard in `tests/conftest.py`. Never point tests at the demo database you want to retain or at production.

This guide did not run those suites. Read [verification](verification.md) for executed evidence and its exact commit boundary; do not transfer historical counts to a changed revision.

## 11. How to study and describe it honestly

Read `App.tsx` and `api.ts`, trace `tickets.create`, then follow `workflow.update` into versioned persistence. Next trace `ai.generate` and `ai.approve`, keeping classification separate from retrieval. Finally inspect tests for the rules you traced. The [API reference](API.md), [architecture](architecture.md) and [32 answered interview questions](INTERVIEW_QUESTIONS.md) provide deeper checks.

Explain what you personally implemented or reviewed, including assisted development when relevant. The strongest defensible claims concern implemented workflow, server permissions, transactions and review-first drafts. There are no established real users, latency/throughput targets, business savings, production rollout or verified live Ollama results. Production work would require representative data, stronger identity/session controls, HTTPS, backups, retention, monitoring and security review; those are gaps, not completed features.
