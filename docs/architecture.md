# Architecture and data model

> **Verification:** Local acceptance and independent source review passed. This is a portfolio demo, not production certification. See the verification record for exact results and remote CI status.

## System boundary

SupportFlow is a modular monolith with a separately built browser client. PostgreSQL is the primary transactional store. Classification and lexical retrieval execute in the backend process on CPU; optional Ollama is an HTTP provider, not an agent/tool executor. Demo mode requires no paid API or model service.

```mermaid
flowchart LR
    Customer[Customer browser]
    Staff[Agent or admin browser]
    UI[React and TypeScript SPA]
    Proxy[nginx in Docker / Vite in development]
    API[FastAPI application]
    Auth[JWT verification and database role checks]
    Workflow[Ticket workflow and operations]
    AI[Draft orchestration and KB retrieval]
    ML[TF-IDF and logistic regression]
    Demo[Simulated template provider]
    Ollama[Optional Ollama HTTP provider]
    DB[(PostgreSQL)]
    Files[(Trusted local model and metrics)]
    Data[Hand-authored synthetic scenarios]
    Customer --> UI
    Staff --> UI
    UI -->|same-origin /api with bearer token| Proxy
    Proxy --> API
    API --> Auth
    Auth --> DB
    API --> Workflow
    Workflow -->|versioned writes and audit transactions| DB
    API --> AI
    AI -->|articles and persisted drafts| DB
    AI --> Demo
    AI -. optional 15-second call .-> Ollama
    AI --> ML
    Data -->|deterministic training| ML
    ML --> Files
```

In Docker, nginx serves the compiled SPA at host port 5173 and forwards `/api` to `backend:8000`; backend is also published at loopback 8010. PostgreSQL is published at loopback 5433 and accessible to backend at `db:5432`. Healthchecks gate startup. Backend's entry command migrates before serving; seed is separately invoked. Only the PostgreSQL volume persists across container recreation. The Python image runs as the non-root `app` user.

In development, Vite proxies `/api` to loopback 8010. SQLite is explicitly opt-in and not a substitute for PostgreSQL row-lock/concurrency verification. The normal request path is synchronous SQLAlchemy with one dependency-managed session per request, not an async database stack.

## Module responsibilities

| Module | Responsibility |
|---|---|
| `config.py`, `db.py` | Environment validation, engine, session lifecycle |
| `security.py`, `auth.py` | Argon2, JWT, request-time role lookup, limiter, registration/login |
| `tickets.py` | Scoped create/list/detail, serialization, audit/commit helpers |
| `workflow.py` | Transition graph, versioned PATCH/reply, response/resolution timestamps |
| `operations.py` | Staff lookup, admin roles/audits, KB writes, analytics |
| `ml.py` | Deterministic training, local artifacts, prediction/report |
| `providers.py`, `ai.py` | Provider boundary, lexical retrieval, draft snapshot and approval |
| `seed.py` | Explicit demo-only fictional database population |
| `main.py` | Router assembly, handled errors, request metadata logging, health |

Frontend separates `Inbox`, `TicketDetail`, `StaffWorkflow`, `AIAssistant`, `Knowledge`, `Analytics`, `Charts`, `Admin` and `Auth`. `api.ts` centralizes bearer transport and structured error messages; `components.tsx` has reusable loading/empty/error states and a keyed data-loading hook. React Router controls UI navigation; backend dependencies are the actual authorization boundary. Tokens are tab-scoped `sessionStorage`, not cookies. There is no Redux/query-cache service or WebSocket/live-push layer.

## Relational model

The diagram describes actual ORM tables and migration fields. Category/status/role values are application-validated strings, not database enum/check constraints. Source snapshots and article IDs are serialized JSON in text columns, **not normalized foreign keys to articles**.

```mermaid
erDiagram
    USERS ||--o{ TICKETS : owns
    USERS o|--o{ TICKETS : assigned_to
    USERS ||--o{ MESSAGES : authors
    USERS ||--o{ AUDITS : performs
    TICKETS ||--o{ MESSAGES : contains
    TICKETS ||--o{ DRAFTS : has
    TICKETS o|--o{ AUDITS : concerns

    USERS {
        int id PK
        string name
        string email UK
        string password_hash
        string role
    }
    TICKETS {
        int id PK
        string title
        text description
        string category
        string priority
        string status
        int customer_id FK
        int assignee_id FK "nullable"
        int version
        datetime created_at
        datetime updated_at
        datetime sla_due_at
        datetime first_response_at "nullable"
        datetime resolved_at "nullable"
    }
    MESSAGES {
        int id PK
        int ticket_id FK
        int author_id FK
        text body
        boolean internal
        datetime created_at
    }
    DRAFTS {
        int id PK
        int ticket_id FK
        int ticket_version
        text body
        text source_snapshot "JSON text"
        text article_ids "JSON text"
        string provider
        boolean simulated
        text warning
        boolean approved
        datetime created_at
    }
    ARTICLES {
        int id PK
        string title
        text content
        string category
    }
    AUDITS {
        int id PK
        int ticket_id FK "nullable"
        int actor_id FK
        string action
        datetime created_at
    }
```

`users.email` is unique. Migration 001 adds indexes on `tickets.customer_id` and `(tickets.status,tickets.created_at)`; migration 002 adds drafts. There are no cascade hard-delete routes or soft-delete fields. The original ticket description stays on the ticket; replies/notes are separate messages. Nullable audit `ticket_id` supports workspace role/KB events. Draft article snapshots deliberately survive KB changes without relying on current article content.

## Ticket and transaction invariants

```mermaid
stateDiagram-v2
    [*] --> open
    open --> in_progress
    in_progress --> pending
    pending --> in_progress
    in_progress --> resolved
    pending --> resolved
    resolved --> in_progress
    resolved --> closed
    closed --> [*]
```

The last edge means terminal workflow state, not deletion. Closed tickets reject new messages/drafts and cannot reopen, but authorized PATCH of other fields remains possible. Customers can edit only title/description via API; staff manage status/priority/category/assignment.

Creation sets priority-derived elapsed-hour SLA deadline. Updates do not recompute it. First public staff message sets the first-response timestamp once; internal notes do not. Resolving sets a timestamp and reopening clears it; there is no complete event-derived resolution history.

Ticket `version` is SQLAlchemy's `version_id_col`. The supplied version pre-check improves errors but is not the sole concurrency defense: ORM updates include the prior version in their SQL predicate. If a concurrent commit wins, `StaleDataError` is rolled back and exposed as 409. Important mutations and audits are added to the same session and committed together, so a failed versioned write does not leave a successful-write audit. This is optimistic concurrency, not a global application lock.

Role changes lock the current admin rows in PostgreSQL and enforce no self-demotion/last-admin removal; assigned staff cannot be demoted to customer until reassigned. The current role is reloaded on each authenticated request instead of trusting a JWT role claim.

## Draft lifecycle and human control

```mermaid
sequenceDiagram
    participant Staff as Staff browser
    participant API as FastAPI
    participant DB as PostgreSQL
    participant Provider as Demo or Ollama
    Staff->>API: POST ticket draft
    API->>DB: Read ticket and current KB
    API->>API: TF-IDF retrieval, top 3 above 0.04
    API->>Provider: Untrusted ticket and article text
    Provider-->>API: Draft text or failure
    Note over API: Failure becomes explicitly simulated demo-fallback
    API->>DB: Persist body, source snapshot, ticket version, audit
    API-->>Staff: Draft plus warning, provider, sources
    Note over Staff: Human reviews; nothing sent yet
    Staff->>API: Approve draft with current version
    API->>DB: Lock draft row and validate versions/status
    API->>DB: Public message + approved flag + ticket update + audits
    API-->>Staff: Approved draft, or 409 on stale/duplicate
```

Approval does not accept replacement text or sources. The persisted body/snapshot has no edit API; immutability is an API contract, not an immutable database/security ledger. PostgreSQL row lock plus ticket compare-and-swap prevents duplicate approval races. Ticket changes/messages invalidate old drafts; KB changes do not invalidate the original source snapshot. Multiple drafts can exist at the same version, but sending one advances the ticket version and invalidates the others. Reload detail after sending.

Retrieval fits TF-IDF on the current articles plus the query, separate from the category classifier. It is lexical ranking, not embedding RAG or semantic search. Draft context is title/description and retrieved articles, not message history. The demo provider is deterministic template assembly. Ollama is synchronous with a 15-second timeout and output validation; live-model behavior remains unverified.

## ML boundary

The classifier uses train-only word unigram/bigram TF-IDF and logistic regression. A fixed first grouped fold of 64 hand-authored rows yields 48 train and 16 holdout. Recorded accuracy 0.9375 and macro F1 0.9365079365079365 apply **only to that tiny synthetic holdout**. See [data notes](../data/README.md). Probability confidence is not calibrated. Classification is read-only; applying a suggested category is an ordinary versioned staff PATCH.

Artifacts are fixed trusted local files and missing artifacts trigger training. Joblib is not a safe arbitrary upload format. Thread and OS-owned cross-process locks serialize initialization, publication and reads; unique staged model/metrics files are each atomically replaced. The pair is not crash-transactional. A local filesystem with working OS locks is required; production artifact lifecycle management remains a separate concern.

## Security boundaries and tradeoffs

- Ownership and note filtering are server-side. Staff access is global within this single workspace; no tenant/company boundary exists.
- Argon2 protects stored passwords; JWT validates required claims, issuer, HS256 and expiry. No refresh/logout revocation, account verification or MFA is supplied.
- The local HTTP deployment and shared published demo accounts are intentional local shortcuts. Non-demo config checks catch obvious defaults, not all unsafe deployments.
- Process-local IP/path limits do not coordinate across workers. nginx overwrites identity headers and the backend trusts only its configured fixed transport peer; clients behind the same NAT still share one IP bucket. A shared limiter store remains future production work.
- Plain-text React rendering avoids directly inserting draft HTML, but sessionStorage remains exposed to JavaScript if XSS occurs. No full CSP or independently audited security guarantee is made.
- Prompt rules and no executable tools narrow the AI attack surface; untrusted ticket/KB instructions and hallucinated content still require review. A snapshot proves what was supplied, not that the reply follows it.
- Audit rows are transactional records, not tamper-evident storage. No backup/retention/deletion/export workflow exists.
- Analytics and retrieval load current rows into memory; substring search and offset pagination are simple but not scaled. No performance benchmark, queue, escalation scheduler or vector database is implemented.

## Verification boundary

[Verification](verification.md) and `artifacts/verification.json` distinguish commands and outcomes. Pytest fixtures rebuild tables from metadata; separate migration checks are needed to validate Alembic. PostgreSQL concurrency cases intentionally skip on SQLite. Playwright exercises the running application with real APIs and creates screenshots/demo records. Remote run `45930070457` passed these gates on Ubuntu 24.04 for commit `a8283e1`; see `../artifacts/github_ci.json`. Production rollout and live Ollama execution remain unverified.
