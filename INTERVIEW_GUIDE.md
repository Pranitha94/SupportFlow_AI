# SupportFlow AI — interview guide

> **Verification:** Local acceptance and independent source review passed. This is a portfolio demo, not production certification. See the verification record for exact results and remote CI status.

This guide is grounded in the current code, not a proposed feature list. Use [architecture](docs/architecture.md), [API](docs/API.md), [data notes](data/README.md) and [verification](docs/verification.md) as supporting material. Describe this as a local portfolio application with fictional records. Do not imply employment experience, real customers, production rollout or measured business impact. Remote CI passed for the exact commit/run recorded in the verification document; do not imply broader deployment certification.

## 1. Project pitch and boundaries

### Thirty-second version

> “SupportFlow AI is a support-workflow portfolio project using FastAPI, PostgreSQL and a React/TypeScript frontend. Customers create and follow conversations; staff manage assignment, status and internal notes. A small TF-IDF/logistic-regression classifier suggests categories, and a knowledge-assisted draft flow requires explicit human approval before storing a public reply. I focused on authorization, optimistic concurrency, transactional audit events and reproducible verification. The demo data is entirely synthetic, and the default reply provider is visibly simulated.”

### Two-minute version

Explain the product flow first: create a ticket, assign and investigate, retrieve guidance, review a draft, approve, observe the customer-visible reply and analytics. Then explain the engineering boundary:

- Modular FastAPI monolith rather than microservices; separate browser SPA.
- PostgreSQL for transactions/locking; SQLite only an opt-in development/test convenience.
- Database role checks and customer scoping are authoritative, not UI hiding.
- Ticket versions prevent lost updates; draft approval sends a persisted immutable-through-API body and sources.
- Baseline ML uses 64 hand-authored scenarios, 48 training and 16 held out. Recorded accuracy is 0.9375, macro F1 0.9365079365079365, **synthetic only**.
- Demo draft generation is a template; Ollama adapter exists but live-model execution has not been verified.
- Compose healthchecks/migrations, explicit seed, regression tests and real browser journeys support local reproducibility. A configured CI workflow is not proof of a remote successful run.

### What problem does it address?

It demonstrates keeping customer context, staff ownership, knowledge and review-first assistance in one workflow. It does **not** establish that a business saved time or improved satisfaction. Such claims would require representative user studies and before/after measurements.

### Why not say “full CRUD” or “autonomous support”?

There is no delete endpoint, and generated drafts never send automatically. Closing is a terminal workflow state, not deletion. No agent tools execute refunds, account changes, password reset, emails or external actions. A public message is stored in the app's conversation, not delivered by email.

## 2. Backend design

### How is the backend organized?

`main.py` assembles routers, handled errors, logging middleware and health. `auth.py`/`security.py` handle sessions and roles. `tickets.py` owns scoped create/list/detail plus serialization and transaction helpers. `workflow.py` extends the ticket router with versioned updates/messages and a transition graph. `operations.py` contains KB, admin and analytics. `ai.py` orchestrates retrieval/drafts; `providers.py` isolates generation; `ml.py` owns training/prediction. `db.py` supplies per-request sessions; `seed.py` is explicitly invoked demo population.

This is a pragmatic small modular monolith, not a full domain-layer/repository architecture. Router modules still contain business logic and SQL. A larger application could extract services and typed response schemas, but claiming those abstractions already exist would be inaccurate.

### Why FastAPI? Is everything async?

FastAPI supplies dependency-based authorization, request validation and OpenAPI generation. Most route handlers are synchronous `def` using synchronous SQLAlchemy sessions and httpx provider calls; this is not an end-to-end async database implementation. Synchronous work can occupy request workers, particularly provider calls/training. There is no background task queue.

### What does Pydantic protect, and what does it not?

It validates string lengths, enums, required versions, dates and numeric query bounds. The code enforces semantic rules such as customer ownership and valid status transitions separately. Login normalizes email and checks a basic shape, not ownership or full email deliverability. Most models use default extra-field handling; approval alone forbids extra fields. Request validation does not prove a request is authorized or semantically safe.

### How are errors represented?

Handled HTTP exceptions return `{error:{code,message}}`; validation returns an `error` with safe field/message details. A stale commit maps to 409 after rollback. Client failures are rendered by shared UI error panels. Unhandled exceptions are not all normalized by a catch-all handler; do not promise uniform custom JSON for every 500.

### What is logged?

Middleware records generated request ID, method, status and duration, and adds `X-Request-ID`/`nosniff`. It does not intentionally include request bodies, passwords or bearer tokens. This is request metadata logging, not a distributed tracing/metrics platform; deployment/access logging still needs separate review.

## 3. SQL, schema and transactions

### Explain the six tables

- `users`: identity, normalized unique email, password hash and role.
- `tickets`: original request, workflow fields, customer/assignee references, version and timestamps.
- `messages`: public replies and staff-only internal notes, linked to author/ticket.
- `articles`: current KB content and category.
- `drafts`: generated body, original ticket version, source/article snapshot JSON text, provider/simulation flags and approval state.
- `audits`: actor, optional ticket, action and timestamp.

`customer_id` is required, `assignee_id` is nullable and must be staff when assigned through the API. Audit ticket reference is nullable for workspace events. Article IDs in a draft are serialized historical references, not enforced foreign keys; the actual article snapshots are stored with the draft. There is no tenant ID, soft-delete column or retention service.

### Why store source snapshots instead of only article IDs?

Current KB content can change after draft generation. The snapshot records what the draft was generated with. This improves review/audit context and avoids silently substituting newer content. Tradeoff: duplicated text and historical retention. Editing an article does not invalidate an existing draft; ticket-version changes do. Snapshot immutability is enforced by absence of an edit API, not database triggers or cryptographic integrity.

### Which indexes exist, and why?

Migration 001 creates a customer ID index and a composite `(status, created_at)` ticket index, in addition to primary keys/unique email. These support ownership and common queue queries. They do not make `%substring%` search fast at scale. No query plan/load benchmark is recorded. PostgreSQL full-text/trigram search and additional workload-driven indexes would be future choices, not current features.

### How does listing avoid leaking customer data?

The base query restricts customer tickets before applying filters/count/pagination. Detail uses a shared ownership-aware scope check. Filtering by assignee/category cannot broaden the base scope. Internal messages are excluded at query level for customer detail, and customer ticket audits are returned as an empty array.

### What does atomic audit mean here?

The mutation and related audit rows are staged in the same SQLAlchemy session and commit. On a version conflict, the session rolls back, so an audit of a successful update cannot survive its failed update. This does not mean every read/login is audited, or that administrators with DB access cannot alter records. There is no external append-only audit ledger.

### Explain optimistic concurrency without hand-waving

A client reads ticket version N and sends N with PATCH/reply/approval. The server first compares the request version to the loaded object for a useful 409. Crucially, `Ticket.__mapper_args__` sets `version_id_col`: SQLAlchemy's UPDATE predicates on the old version and increments on a successful update. If two sessions load N, only one update wins; the other raises `StaleDataError` and rolls back. A pre-check alone would have a time-of-check/time-of-use race.

On 409, the client must refresh, inspect the winning change and intentionally retry. Blindly incrementing a stale version would defeat user intent. Even message writes update the parent ticket timestamp, so they participate in its versioning. A reply endpoint returns a message, not the new ticket version; callers fetch detail for the next write.

### Where are pessimistic locks used?

Draft approval selects its draft row `FOR UPDATE` on PostgreSQL. Alongside ticket version checks/CAS, it prevents repeated overlapping sends. Role changes lock the administrator set to guard last-admin decisions. SQLite does not provide the same `FOR UPDATE` semantics; PostgreSQL-specific concurrency tests skip under SQLite.

### What do migrations add beyond ORM metadata?

Alembic 001 creates the foundation schema and ticket indexes; 002 adds drafts. The container migrates before starting the server. Tests normally drop/recreate ORM tables rather than migrating, so migration compatibility must be checked separately. The configured workflow explicitly exercises upgrade, seed idempotency, downgrade and re-upgrade on a dedicated test database. Never describe metadata-only pytest success as migration verification.

### Example SQL discussion (illustrative, not another implementation)

```sql
-- Ownership scope must be present before filtering/pagination.
SELECT id, title, status, version
FROM tickets
WHERE customer_id = :current_user_id AND status = :status
ORDER BY created_at DESC, id DESC
LIMIT :page_size OFFSET :offset;

-- Conceptual compare-and-swap performed by versioned ORM updates.
UPDATE tickets
SET title = :new_title, version = :next_version
WHERE id = :ticket_id AND version = :previous_version;
```

Use bound parameters. Application queries are SQLAlchemy expressions, not concatenated user text into SQL. A zero-row versioned update must not be silently accepted. The listing search uses bound `ilike` values, but `%`/`_` still have wildcard semantics and the search is title/description, not conversation-message search.

## 4. Workflow semantics and corner cases

### What transitions are valid?

`open -> in_progress`; `in_progress -> pending/resolved`; `pending -> in_progress/resolved`; `resolved -> in_progress/closed`; closed has no outgoing transition. Setting the same status is allowed. Resolving sets `resolved_at`; returning to in_progress clears it. Closed rejects new messages/drafts, but metadata/title PATCH is not globally forbidden for closed tickets. Be precise: terminal status does not mean every field is immutable.

### Who can assign or update tickets?

Customers own their own tickets and may PATCH title/description only. Staff can manage all tickets and update title/description/category/priority/status/assignee. Assignee must exist and have agent/admin role; explicit null unassigns. Staff access is global, not limited to their own assignments. Creating as staff still uses the authenticated user as `customer_id`; there is no create-on-behalf API.

### How do SLA and response timestamps work?

Creation uses elapsed hours: urgent 4, high 8, medium 24, low 48. There is no working-day/calendar/pause handling or scheduled escalation. Priority changes do not recalculate deadlines. The first public staff message sets first response once; internal notes and customer messages do not. Seed data uses illustrative historical timestamps and uniform 24-hour deadlines, deliberately not a perfect replay of creation rules.

### How are admin role changes guarded?

Admins cannot demote themselves; the last admin cannot be removed; a staff user with any assigned ticket cannot become a customer until reassigned. There is no user deletion/deactivation feature. Roles are fetched from the DB on the next request, so an existing token does not preserve removed staff powers. The browser's cached user/navigation may remain stale until session refresh; server checks still decide access.

## 5. Authentication, security and threat model

### Why Argon2 instead of encryption or plain hashing?

Passwords are verified using pwdlib's recommended Argon2 hashing. A password hash is intentionally one-way and expensive to guess, unlike reversible encryption or a fast general-purpose digest. The code never returns password hashes in public user serialization. This does not replace credential stuffing protection, email verification, secret handling or HTTPS.

### What's in the JWT, and what is checked?

HS256 token claims include subject user ID, issued-at, two-hour expiry and configured issuer. Decoding pins HS256, checks issuer, requires those claims and validates expiry; then it loads the current database user. There is no role embedded as the authorization truth. No refresh token, token blacklist, server logout revocation or key rotation service is implemented.

### Where are tokens stored, and what is the tradeoff?

The frontend keeps a token in memory plus tab-scoped `sessionStorage`. Reloads can restore it; logout removes the local token, and a 401 dispatches a session-expired event. Storage is JavaScript-readable, so an XSS vulnerability could expose it. HttpOnly secure cookies are a possible alternative but require deliberate CSRF/same-site/session design. Do not claim this app uses that alternative. No cookie-auth flow or broad CORS policy is implemented.

### What does role-based access miss?

Roles are coarse and workspace-global. There is no tenant/company isolation, per-KB ACL, per-team agent scope or field-level policy framework. Customer ticket isolation and staff-only notes are implemented, but that is not enterprise multi-tenancy. HTTP endpoint authorization cannot protect against someone with direct privileged DB/file access.

### What are the rate-limit weaknesses?

A process-local, thread-synchronized deque tracks 15 calls per client IP/path in a rolling minute for login/register/classify/draft. nginx overwrites identity headers; the backend trusts a single `X-Real-IP` only from its allowlisted fixed proxy peer, with Uvicorn transport rewriting disabled. It is not shared across workers, durable, user-based or a full abuse strategy. Users behind the same NAT still share a bucket. A distributed limit/store remains future hardening. Approval/message/ticket operations are not covered by this limiter.

### Is non-demo mode production-ready?

No. Settings reject short/local-prefixed JWT secrets and database URLs with `local_only`. This catches obvious defaults only. Compose intentionally enables demo mode, fixed local database credentials and loopback HTTP. Production would need HTTPS/reverse-proxy policy, real secret management, token/account lifecycle, backups, monitoring, retention, security review and deployment-specific authorization validation. The backend container is non-root, but one control does not certify the whole system.

### What about XSS, SQL injection and prompt injection?

React renders conversation/draft text normally rather than injecting HTML; SQLAlchemy binds query values. These are useful design choices, not a completed penetration test. The Ollama system prompt treats ticket/KB text as untrusted, forbids actions/commitments and asks for source-bound text. No provider has tool access. Prompt injection can still influence content, and lexical retrieval can surface malicious KB text. Human review and source visibility are required; do not call it prompt-injection-proof.

## 6. ML: explain every number

### Why this baseline?

Word unigram/bigram TF-IDF and logistic regression are fast, CPU-friendly and understandable for a small labeled-text demonstration. They provide a baseline before adding model complexity. The pipeline uses sublinear term frequency, `C=4`, random state 42, and up to 1000 solver iterations. There is no transformer, embedding model, fine-tuning, hyperparameter search or production model registry.

### What is the provenance?

Exactly 64 hand-authored fictional English support scenarios, 16 in each category: account, billing, general, technical. Each has an independent group identifier and text; no scraped material or private customer records. There is no separate text generator. Some scenarios describe capabilities of a fictional supported product, not features of SupportFlow itself.

### How was leakage addressed?

`StratifiedGroupKFold` with four splits, shuffle and seed 42 produces train/test indices; only the first fold is used. Groups do not cross the boundary, and TF-IDF fits only training examples. Presently each group has one row, so the grouped structure mainly establishes discipline for future variants. It cannot eliminate shared author/style/semantic bias or make 64 rows representative. Do not say four-fold cross-validation average: this is one 48/16 holdout.

Seeded database tickets reuse selected source text, including holdout scenarios. Showing them in the UI is not an independent evaluation. Changing data, dependency versions or fold strategy can change reported results; pinned dependencies and recorded group lists support reproducibility.

### What were the actual results?

`artifacts/model_metrics.json` records 0.9375 accuracy and 0.9365079365079365 macro F1 on the 16-row holdout. Each class has four holdout examples. Account/general classify perfectly in that set; billing precision is 0.8 and recall 1.0; technical precision 1.0 and recall 0.75. The sole recorded error is an actual technical example predicted billing. Rows/columns of the confusion matrix are in `account,billing,general,technical` order. Never call this a customer-ticket accuracy result.

### Why macro F1?

Accuracy reports overall correct classification; macro F1 weights each class equally when averaging class F1, helping reveal class failures. Here classes are balanced and the set is tiny; neither metric establishes production reliability or minority-class fairness. Precision describes correctness among a predicted class, recall describes how much of an actual class was found. Explain the per-class report rather than quoting only the largest number.

### Is confidence calibrated? Why 0.65?

Confidence is maximum `predict_proba`; it is uncalibrated. `needs_review` is true below a hard-coded 0.65 heuristic. No calibration curve, threshold cost optimization or real-world review-load experiment exists. Even above threshold, the UI asks for human review. Classification returns a suggestion and does not mutate the ticket; applying it is a separate versioned staff action.

### What is the artifact security concern?

Joblib deserialization is trusted-code loading, not safe arbitrary data parsing. The app reads a fixed local path, with no model upload endpoint. Never load untrusted replacement files. Missing model or metrics triggers training under thread and OS-owned cross-process locks, which also coordinate readers. Both files are staged uniquely and replaced atomically per file; they are not a crash-transactional pair. The local filesystem must support OS locks. Production would still need an offline artifact release/validation pipeline and access control.

### What would make evaluation credible next?

With consent and privacy controls, collect representative labeled data, define ambiguous/multi-label policy, adjudicate labels, split related incidents/templates together, keep a later untouched test set, calibrate on separate data, quantify uncertainty, evaluate drift and human review cost. Do not tune repeatedly on the current holdout and still call it untouched. These are future steps, not implemented production MLOps.

## 7. GenAI, retrieval and approval integrity

### Is this RAG?

It is knowledge-assisted drafting with lexical retrieval: TF-IDF over article title/content plus query, cosine similarity, up to three articles above 0.04. Calling it embedding/vector-database RAG would be wrong. Retrieval is recomputed over current articles and uses ticket title/description, not full conversation history. Stopword-only content is handled as no relevant material rather than crashing on empty vocabulary.

### Distinguish demo from Ollama

Demo is deterministic text assembly: a polite template around the top article, or a clarification request with no relevant article. It is clearly labeled simulated. Ollama sends a system instruction plus serialized untrusted ticket/articles to `/api/chat`, nonstreaming, synchronous, timeout 15 seconds. Prompt asks for under 1500 characters; runtime rejects empty or over-5000-character output. Those are different constraints, not a strict 1500-character runtime cap.

Live Ollama model execution is unverified; tests exercising failure/fallback do not establish model quality. Any provider exception yields `demo-fallback`, `simulated=true` and an explicit warning. The metrics API's configured provider/ready status is not a provider health check.

### Why persist drafts server-side?

If approval trusted arbitrary client-supplied text or sources, a caller could replace the reviewed draft or forge its provenance. Instead the draft stores body, source snapshot, provider labels and ticket version. Approval only accepts a version and rejects extra fields. It sends the stored body, marks approved and records message/audits in one transaction.

### What invalidates a draft?

Any actual ticket version change, including replies/notes or workflow edits. Draft creation itself does not advance the version. Multiple drafts may exist for a version, but approving one changes the ticket and makes the others stale. A KB edit does not invalidate historical snapshots. The UI clears its current draft on ticket/version changes; the server checks independently. There is no exposed draft history/edit/delete endpoint.

### Does review prevent every harmful reply?

No. Sources may be wrong or incomplete; the model can ignore them; reviewers can make mistakes. No auto-tools and explicit approval limit impact, but human approval is a control, not factual verification. No refund, credit, timeline or account-change commitment should be accepted without authorized evidence. The default template/provider does not prove a live LLM is grounded.

## 8. Frontend engineering

### Explain route and component boundaries

`App.tsx` restores `/auth/me` and renders role-appropriate routes. Shared layout supplies desktop/mobile navigation. Inbox owns filters/pagination; detail owns conversation/reply; staff workflow and copilot are separate components. Knowledge owns client-side article filtering/admin editor. Analytics renders API metrics and Recharts; Admin owns roles/audits. `api.ts` centralizes headers and error extraction; shared components supply feedback and resource loading.

Routes include `/tickets`, `/tickets/new`, `/tickets/:id`, `/knowledge`; staff gain `/dashboard` and `/analytics`; admins gain `/admin`. Hiding a route is UX, not permission enforcement. The backend checks every protected operation.

### How is state/fetching handled?

Component state and a keyed `useResource` hook, not a global data cache. Its effect tracks an active flag to avoid applying a late result after cleanup; this is not cancellation of network requests. Filter changes reset page and trigger API loads. Search is not debounced. Writes explicitly reload data. There are no WebSockets, optimistic local mutations or automatic collaborative updates.

### What does TypeScript guarantee?

It checks local types and component/API usage during typecheck/build. Generic `api<T>` is a compile-time assertion over JSON, not runtime schema validation. Backend Pydantic validates inputs, while TypeScript alone cannot guarantee a server response matches the declared type. Better generated/runtime-validated contracts would be a future improvement.

### How are empty/error/loading and conflicts shown?

Reusable loading indicators, empty states and error panels with retry are rendered around API calls. Busy state disables actions during writes. Errors preserve meaningful backend messages, including refresh-and-retry conflicts. Null analytics averages are shown as not measured, not invented values. This is not exhaustive UX/accessibility certification.

### What responsive/accessibility work is present?

Labeled controls, focus styles, semantic buttons and mobile navigation; browser automation covers a 390×844 viewport and checks KB overflow. This does not establish WCAG conformance, screen-reader correctness everywhere, Safari/Firefox/mobile-device support or a complete accessibility audit. Charts include interactive controls, but do not overclaim every chart's nonvisual accessibility.

### How are frontend/API origins connected?

The app uses relative `/api` requests. Vite proxies to host port 8010 in development; nginx proxies to backend container port 8000 in Docker. SPA fallback serves `index.html` for deep links. A custom published Docker backend port does not change nginx's internal upstream; a local Vite backend port change requires updating its configured dev proxy. No wildcard CORS workaround is installed.

### What frontend tradeoffs remain?

No global query caching, debounce, pagination cursor, offline support or live collaboration. The recorded production build includes a large-chunk warning; route/chart code splitting could reduce initial payload. This is a build observation, not a performance benchmark or proof of poor/good user latency. Customer title/description edits exist in the API but no general edit form is offered in the current UI.

## 9. Analytics semantics worth explaining

Analytics filters tickets by UTC creation date, not events occurring within the window. Open is open+in_progress; resolved is resolved+closed. First-response and resolution means use matching tickets with recorded timestamps, and null means no observations. Reopening clears current resolved_at, so it is not historical resolution-cycle analysis.

SLA compliance denominator is resolved or already overdue tickets; unresolved not-yet-due tickets are excluded. An overdue unresolved ticket counts against compliance. Workloads group unresolved tickets by assignee **display name**, so duplicate names can merge. Trend resolution buckets may fall outside the creation-date range because the ticket cohort was selected first. Calculations load matching rows into Python memory. These design choices must be disclosed when interpreting charts.

All seeded timestamps and traffic are fictional. A changing real API count is not a measured real business KPI. Query-side aggregation/unique-ID workloads, event history and data quality rules would be sensible extensions.

## 10. Testing and delivery

### What evidence exists?

The worker command log records four passing Chromium journeys using real application APIs against the Docker app: customer, agent, admin/KB/analytics and mobile registration/navigation. Screenshots are captured under `artifacts/screenshots`. Backend tests cover authentication/authorization, workflow/conflicts, operations, seed, ML, draft safety and database safeguards; PostgreSQL-specific cases exercise overlapping writes/approvals. Read `docs/verification.md` and the raw command log for exact executed results, including intermediate failures and reviewed final state.

This guide does not claim to rerun the suites. Live Ollama, production deployment and load/security certification remain unverified. Remote CI is verified for commit `a8283e1` and run `45930070457`; its PostgreSQL/SQLite tests, migration/seed, Compose, build and browser gates passed.

### Why both API tests and real browser tests?

API tests target edge conditions cheaply: forbidden roles, cross-customer detail, internal notes, invalid transitions, stale versions and approval payload substitution. Browser journeys catch integration/UI contracts: selectors, proxy/auth flow, draft review controls, chart filtering, mobile navigation and rendering. Neither replaces concurrency tests or an independent security evaluation.

### How are destructive tests contained?

`tests/conftest.py` drops/recreates tables around tests. It permits SQLite only at `./test.db` or memory, and requires non-SQLite database names ending `_test` before importing the database module. A naming guard is not a sandbox: use separate credentials/database and never grant access to production. Browser tests intentionally mutate the local seeded demo database instead, so they require a dedicated demonstration environment.

### What does the CI file actually do?

It installs pinned dependencies/Chromium, builds and waits for Compose, explicitly seeds demo data, creates a separate PostgreSQL test DB, exercises migrations/seeding, runs PostgreSQL then SQLite regressions, typechecks/builds frontend, runs browser journeys and uploads evidence before teardown. Workflow presence says what will be attempted; only a real remote run establishes remote success. Do not label configured checks as already green.

### Describe startup and persistence

Docker backend runs Alembic then Uvicorn after database health. Frontend waits for backend health; health itself runs a DB query. Seed is separate and demo-only. PostgreSQL persists in a named volume, but classifier artifacts live in the backend container and retrain if missing after recreation. `down` preserves DB; `down -v` destroys it. Host development uses Python 3.11 virtualenv, Node/npm and Vite. SQLite is explicit, not an automatic fallback hiding a failed PostgreSQL connection.

### What does idempotent seed mean here?

Missing users are checked by email, articles by title, tickets by title. Running it again does not duplicate matching records, but does not reset edited passwords, roles, content or workflow. Modified titles can defeat title-based identity. It is local demo convenience, not a production migration/import engine. It creates four initial fictional users, four articles and sixteen scenario-derived tickets.

## 11. Tradeoffs and future design — label proposals clearly

| Current choice | Why reasonable for demo | Limit / proposed next step |
|---|---|---|
| Modular monolith | Simple transactions/debugging | Extract services only when scale/ownership warrants |
| Synchronous provider call | Small understandable integration | Queue/cancel/budget generation and apply backpressure |
| TF-IDF classifier | Reproducible CPU baseline | Representative labels, calibrated evaluation, drift monitoring |
| Lexical KB retrieval | No external service/index | Evaluate semantic/hybrid retrieval and relevance tests |
| Snapshot JSON text | Historical review context | Retention/version policies and validated artifact lineage |
| SessionStorage JWT | Tab-local demo auth | Deliberate secure session/identity lifecycle design |
| Process-local limiter | Minimal abuse control | Shared store and trusted proxy strategy |
| Offset/substring inbox | Straightforward small data | Cursor/search index after measured query plans |
| In-memory analytics | Clear formulas | SQL aggregation, event history, data quality checks |
| Database audit rows | Atomic with writes | Access controls, retention, external tamper evidence |
| Demo-only accounts | Reproducible showcase | Remove seed identities/secrets before any deployment |

If asked how to scale, start with measurements: DB query plans/indexes, provider worker occupancy, memory use in analytics/retrieval and browser bundle loading. Do not invent requests-per-second targets or assume microservices solve every bottleneck. A sensible next design could use durable draft jobs with ticket-version revalidation, outbox delivery for real external messaging, model release controls and tenant-scoped access, but none is implemented today.

## 12. Discussion prompts and self-check

Be ready to trace these without relying on slides:

1. A customer guesses another ticket ID: where does it stop, and why 404?
2. A user tries to register with role admin: why is the resulting role still customer?
3. Two agents write at version N: why isn't a Python pre-check enough?
4. A message insert succeeds but ticket CAS fails: why must the whole transaction roll back?
5. Two approvals race: what do PostgreSQL row locking and ticket versioning each contribute?
6. An admin edits KB after draft generation: what sources will approval use?
7. A user alters approval JSON to include body: why reject instead of ignoring it?
8. A note is internal: why doesn't it set first_response_at, and where is it filtered?
9. A ticket is reopened: what happens to resolution analytics?
10. An Ollama request times out: how is fallback distinguished from real provider output?
11. The classifier reports high confidence on a seed ticket: why isn't that a production result?
12. SQLite tests pass: what PostgreSQL and migration behavior remains to verify?
13. A new deployment lacks model artifacts: when does training happen, and what concurrency issue remains?
14. A role is changed while a token remains valid: which data determines the next request's permissions?
15. A dashboard number is null: why is “not measured” better than zero?

### Code-reading rehearsal

Follow one real route through request validation → dependency authorization → ownership scope → version/transition rules → database writes/audit → commit/error mapping → frontend reload. Then trace a draft from retrieval/provider through persistence and approval. Know where each guarantee is enforced and where it is only a convention.

### Safe closing statement

> “The strongest parts of this project are explicit authorization boundaries, transactional workflow/concurrency behavior, and an honest, review-first AI integration. The largest gaps are representative evaluation data and production operational/security hardening. The synthetic metrics and local browser results show this implementation working in its stated demo setting, not business effectiveness at scale.”
