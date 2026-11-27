# SupportFlow AI: 32 answered interview questions

Use these to explain the code in plain language, not as claims of employment or production experience. File references are relative to the repository root. For a first reading, use the [beginner guide](BEGINNER_GUIDE.md); for deeper discussion, use the [existing interview guide](../INTERVIEW_GUIDE.md). Test counts belong to dated execution evidence, not this question bank.

## Product and frontend

### 1. What does this project actually do?

It keeps fictional customer requests, staff ownership, conversation messages, knowledge and reviewed reply drafts in one local workspace. Customers open and follow their own tickets; staff manage workflow; admins manage articles and roles. The default replies are simulated templates. It demonstrates working application rules, not measured business savings. Start with `frontend/src/App.tsx` and `backend/main.py`.

### 2. Why use a modular monolith instead of microservices here?

One backend process is simpler to run, debug and transact against one database. Modules such as `tickets.py`, `workflow.py`, `operations.py` and `ai.py` separate responsibilities without separate deployments. It is not a full service/repository-layer architecture: routes still contain SQL and business logic. Separate services would add operational costs without demonstrated demand.

### 3. How does React choose which screens a user sees?

`frontend/src/App.tsx` restores the user through `/auth/me`, then React Router selects screens by URL. Customers get tickets and knowledge; staff also get dashboard/analytics; admins get administration. That is navigation logic, not access control. A caller can bypass the browser, so backend dependencies must authorize every protected operation.

### 4. Trace clicking Create ticket from browser to database.

`NewTicket.tsx` gathers inputs and `api.ts` sends JSON to `/api/tickets`. Vite or nginx forwards it to FastAPI. `backend/tickets.py` validates the body, resolves the authenticated user, creates the ticket with that user as customer and records an audit in the same transaction. The returned record lets the UI open the new conversation. No static mock response is needed.

### 5. Where does frontend state live, and how does it handle stale requests?

Components hold local state and `components.tsx` supplies a keyed resource hook with loading/error/empty handling. Its cleanup prevents late results from updating an obsolete effect; it does not cancel the request. Writes reload data. There is no global query cache, debounce or WebSocket synchronization, so another tab's changes require a reload/request to appear.

### 6. Does TypeScript prove that API responses have the right shape?

No. `frontend/src/types.ts` and the generic `api<T>` helper catch local compile-time mistakes, but returned JSON is asserted as T, not runtime-validated. Backend Pydantic models validate request bodies separately. Generated contracts or runtime response validation would improve that boundary; they are not already implemented.

### 7. What is meaningful about the mobile and error-state work?

Shared components show loading, empty results, retryable errors and busy actions, while layout/styles support narrow screens. `e2e/journey.py` exercises a narrow browser viewport. That establishes specific browser behavior, not every phone, browser, screen reader or WCAG requirement. Similarly, a build completing is not a measured page-load performance result.

## Backend, SQL and workflow

### 8. Is the FastAPI backend fully asynchronous?

No. Normal handlers use synchronous SQLAlchemy sessions, and Ollama uses a synchronous HTTP request. FastAPI still supplies validation, dependencies and OpenAPI, but provider work or on-demand training can occupy a request worker. `backend/db.py`, `providers.py` and `ml.py` show that boundary. There is no durable job queue.

### 9. Why does the database need six tables?

`backend/models.py` separates users, tickets, messages, articles, drafts and audits. A ticket has one owner and many messages/drafts; a message also names its author. Articles store current guidance, drafts preserve the body/sources reviewed, and audits record actions. Separating these avoids copying an entire conversation into the ticket description. It is one workspace: no tenant/company table exists.

### 10. Which fields are real foreign keys, and which are snapshots?

Tickets reference customer/assignee users; messages reference tickets/authors; drafts reference tickets; audits reference actors and optionally tickets. Draft article IDs and source snapshots are JSON serialized into text, not foreign keys to current articles. This preserves historical context after a KB edit, at the cost of duplicated text and a need for future retention rules. See `backend/models.py`.

### 11. How does ticket search preserve customer privacy?

`backend/tickets.py` restricts the base query to a customer's own tickets before filters, count and pagination. Detail uses `scoped`, which returns 404 for a foreign ticket. Customer messages are filtered to public ones, and ticket audits are omitted. Searching by assignee or category cannot broaden the original ownership scope. Staff have global workspace access.

### 12. Why can two agents not silently overwrite the same ticket?

Each write supplies the version previously read. `workflow.check_version` catches an obvious stale request, but `Ticket.__mapper_args__` enables SQLAlchemy's database-level version predicate too. If concurrent sessions both read N, a winning update changes it and the loser raises `StaleDataError`. `tickets.commit` rolls back and returns 409. A Python pre-check alone would still race.

### 13. Why save an audit in the same transaction as the mutation?

If a message, ticket update and related audit commit together, they either succeed together or roll back together. A losing versioned write cannot leave an audit claiming that write succeeded. `tickets.audit`, `tickets.commit` and `workflow.add_message` implement this. It is transactional consistency, not a tamper-proof compliance ledger or a record of every read/login.

### 14. What does closing a ticket mean in this implementation?

`workflow.TRANSITIONS` permits open to in_progress, in_progress/pending to resolved, resolved to in_progress or closed, and no outgoing transition from closed. Closed tickets reject new messages/drafts, but allowed edits to other fields are not universally frozen. There is no hard-delete or soft-delete endpoint. Calling it full CRUD would be misleading.

### 15. How are SLA and response-time numbers calculated?

Ticket creation sets an elapsed-hour deadline by priority: urgent 4, high 8, medium 24, low 48. Changing priority does not recalculate it. The first public staff reply sets first_response_at once; internal notes do not. There is no business-hours calendar or escalation scheduler, and seed timestamps/deadlines are illustrative. See `tickets.py`, `workflow.py` and `seed.py`.

### 16. What do the indexes and migrations accomplish, and what do they not?

`001_foundation.py` creates the foundation schema plus customer and status/created-time ticket indexes; `002_drafts.py` adds saved drafts. Indexes support suitable lookups, but do not prove fast substring search or a scaled inbox. Alembic evolves deployed schemas; pytest's metadata table creation alone cannot test migrations. Query plans and load measurements would be needed before optimization claims.

## Authentication and security

### 17. What happens between password login and a protected request?

`auth.py` verifies the Argon2 password hash and `security.py` issues a two-hour HS256 JWT. A later request includes it as a bearer token. The backend checks required claims, issuer, signature/algorithm and expiry, then loads the current database user. A JWT identifies the caller; it does not replace authorization checks or encrypt conversation data.

### 18. Why look up the current role instead of trusting a token role?

A role change should affect an existing session on the next request. `security.current` loads the database user, and `staff`/`admin` inspect that user's current role. An old token therefore does not preserve removed staff powers. Browser menus can remain stale until refresh, but the API still decides. Registration creates a customer, not a caller-selected privileged role.

### 19. What is the tradeoff of sessionStorage and local logout?

`frontend/src/api.ts` keeps a tab-scoped token that survives reloads and clears on logout. It is accessible to JavaScript, so XSS could expose it. Logout does not revoke the server-valid JWT; there is no refresh/revocation system. HttpOnly cookie sessions are a possible alternative requiring deliberate CSRF/session design, not something this app already uses.

### 20. Which abuse and administrator protections exist, and where do they stop?

`security.py` rate-limits selected IP/path pairs in memory and trusts forwarded identity only from the configured proxy peer. It is not distributed, and NAT users share a bucket. `operations.py` prevents self-demotion, last-admin removal and demoting assigned staff before reassignment; assignment and role changes coordinate row locks. These controls do not establish multi-tenancy, MFA, complete account lifecycle or a security certification.

## ML and reviewed drafting

### 21. Why choose TF-IDF plus logistic regression for classification?

`backend/ml.py` gives a small, reproducible CPU baseline. TF-IDF weights words/word pairs; logistic regression maps those features to account, billing, general or technical. It is easier to inspect and run locally than a larger model for this small dataset. It is not an LLM, embedding model, fine-tuning run or production model registry.

### 22. What exactly was the dataset split, and how was leakage limited?

The source JSON contains 64 hand-authored fictional scenarios with unique groups. The first split of seeded four-way StratifiedGroupKFold produces 48 training and 16 holdout rows; TF-IDF fits only training text. This is one holdout, not a four-fold average. Unique groups currently have one row each and cannot eliminate shared author/style bias. See `data/README.md` and `backend/ml.py`.

### 23. How should the reported model numbers be described?

`artifacts/model_metrics.json` records accuracy 0.9375 and macro F1 0.9365079365079365 on 16 synthetic holdout examples after training on 48. Accuracy summarizes overall correctness; macro F1 gives each category equal weight. Neither establishes real customer performance. Seed tickets reuse scenario text, including some holdout examples, so classifying a seed ticket is not new evaluation.

### 24. Does a high confidence automatically update the ticket?

No. `ml.predict` returns an uncalibrated maximum probability and flags review below a hard-coded 0.65 heuristic. `/classify` is read-only, while `AIAssistant.tsx` uses a separate versioned PATCH for Apply category. High confidence is not evidence that the suggestion is safe or correct; the threshold was not optimized on real review costs.

### 25. Is knowledge retrieval the same model as category classification?

No. `ai.retrieve` independently fits TF-IDF on current article title/content plus the ticket query and ranks cosine similarity, selecting up to three articles above 0.04. It uses title/description, not full conversation history. This is lexical retrieval without embeddings or a vector database. Loading all articles keeps the demo simple but is not a scaling benchmark.

### 26. What is simulated, and what happens if Ollama fails?

`DemoProvider` assembles a template using relevant guidance or a clarification request. Optional `OllamaProvider` calls `/api/chat` synchronously with a 15-second timeout. Live execution is unverified. Exceptions produce `demo-fallback`, simulated=true and an explicit warning; they must not be presented as successful model output. A metrics endpoint saying ready is not a provider connectivity test.

### 27. Why persist a draft before human approval?

`ai.generate` stores the reply body, source snapshot, provider labels and ticket version so the server can later send exactly that stored content. Approval accepts a version only and forbids extra fields; a caller cannot substitute a body or sources in the approval JSON. Historical sources remain visible even after KB edits. Immutability is an exposed-API contract, not database-enforced append-only storage.

### 28. How are duplicate and stale draft sends prevented, and is that enough for AI safety?

`ai.approve` locks the draft row on PostgreSQL, checks its approval state and ticket version, then commits the stored reply, approval flag, ticket change and audits together. A ticket edit/message invalidates old drafts; KB edits do not invalidate snapshots. Human approval and no executable tools limit impact, but reviewers and sources can still be wrong. They do not guarantee factuality or prompt-injection resistance.

## Testing, delivery and engineering honesty

### 29. Why have API tests, PostgreSQL tests and browser journeys?

API tests cheaply cover denied roles, foreign IDs, invalid transitions and stale payloads. PostgreSQL concurrency cases exercise overlapping writes/approvals that SQLite cannot establish. `e2e/journey.py` checks real UI/API integration, including mobile navigation, and writes fictional records/screenshots. None proves live LLM quality, representative ML performance or complete security. Exact current results require executed evidence, not a test-file count.

### 30. What keeps destructive tests away from valuable data?

`tests/conftest.py` drops/recreates tables and guards database selection: permitted SQLite test locations or a non-SQLite database name ending _test. Use a dedicated disposable database with separate credentials anyway; a naming guard is not a sandbox. Browser journeys instead modify the seeded local demo. Metadata-based pytest setup also means migration validation must be run separately.

### 31. What does Docker/CI delivery prove, and what survives restart?

Compose healthchecks order startup, backend runs Alembic before Uvicorn, and seed is explicit. nginx serves the built frontend and proxies `/api`. PostgreSQL's named volume survives normal down; down with -v destroys it. Model files lack a persistent Compose mount and can retrain when missing. The CI file defines gates; only recorded output proves a specific run passed. Local containers and remote CI are not public production deployment.

### 32. What would you say about your contribution and the largest remaining gaps?

Describe the code you personally implemented or reviewed and disclose assisted development when relevant. Do not invent employer experience, users, time savings or load numbers. The project demonstrates server permissions, transactional workflow and reviewed drafts; its largest gaps are representative evaluation and operational/security hardening. Real deployment needs deliberate HTTPS, identity/session lifecycle, secrets, backups, retention, monitoring and security review. See [truthful resume bullets](../RESUME_BULLETS.md) and [verification evidence](verification.md).
