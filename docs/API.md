# API reference

> **Verification:** Local acceptance and independent source review passed. This is a portfolio demo, not production certification. See the verification record for exact results and remote CI status.

Implemented routers: `backend/auth.py`, `tickets.py`, `workflow.py`, `operations.py`, `ai.py`. This document describes their current behavior; the running schema is available at backend `/openapi.json` and Swagger UI at `/docs`.

## Transport and conventions

Default direct backend base: `http://127.0.0.1:8010`. All application endpoints start `/api`. The browser calls the same-origin `/api` through Vite or nginx; there is no permissive CORS middleware. JSON requests use `Content-Type: application/json`. Authenticated requests send `Authorization: Bearer <access_token>`.

IDs and versions are integers. Datetimes are serialized ISO 8601 with timezone information (UTC assumed for naive SQLite values). `customer`, `agent`, `admin` are roles. **Staff** means agent or admin. Staff are workspace-wide, not restricted to their assigned tickets. A customer sees only tickets whose `customer_id` matches their database user ID. Out-of-scope ticket IDs return 404 rather than disclosing existence.

Categories: `billing`, `technical`, `account`, `general`.
Priorities: `low`, `medium`, `high`, `urgent`.
Statuses: `open`, `in_progress`, `pending`, `resolved`, `closed`.

No DELETE, bulk import, attachment, email delivery, refresh-token or logout/revocation endpoint is implemented. A sent reply is a stored public conversation message, not external email.

### Success and errors

Default success is 200; creation endpoints documented below return 201. Lists are arrays or explicit page envelopes, depending on endpoint. Page envelopes use `items`, `total`, `page`, `page_size` (no cursor/`has_more`).

Handled HTTP errors:

```json
{"error":{"code":"409","message":"Ticket changed. Refresh and retry."}}
```

Pydantic/request validation:

```json
{"error":{"code":"validation","message":"Invalid input","details":[{"field":"body.version","message":"Field required"}]}}
```

The exact field/message depends on the failure. Unexpected application exceptions return a generic JSON 500 without exception text. Framework routing errors can still use their standard response shape; no internal detail should be inferred from a generic failure. Responses traversing the logging middleware include `X-Request-ID` and `X-Content-Type-Options: nosniff`; structured application logs record request ID, method, status and duration, not request contents or credentials.

Common statuses: 401 missing/invalid/expired bearer; 403 insufficient role; 404 absent or inaccessible resource; 409 duplicate email/stale ticket/stale or already approved draft; 422 invalid input/workflow/guardrail; 429 endpoint rate limit. Rate limiting is process-local, per client host/path, 15 calls per rolling minute on register, login, classify and draft generation.

## Health and authentication

| Method/path | Access | Request/result |
|---|---|---|
| `GET /api/health` | Public | Runs DB `SELECT 1`; returns `{"status":"ok","database":"postgresql"}` or dialect `sqlite` |
| `POST /api/auth/register` | Public, limited | `{name,email,password}`; 201 session; always creates customer |
| `POST /api/auth/login` | Public, limited | `{email,password}`; session |
| `GET /api/auth/me` | Authenticated | Public user object |

Public user: `{id,name,email,role}`; no password hash. Session: `{access_token,token_type:"bearer",user}`. JWT is HS256 with required `sub`, `iat`, `exp`, `iss`, two-hour expiry and configured issuer. Authorization reloads the user from the database on every request, so role changes take effect without waiting for token expiry. There is no refresh/revocation service.

Email is trimmed/lowercased and checked for `@` plus a dot in the domain (not full ownership/deliverability verification), maximum 254 characters. Password length is 10–128 characters; name length 1–100. Registration ignores unsupported fields such as role rather than assigning them. Only draft approval explicitly forbids extra request fields.

### Shell example (POSIX / Git Bash)

These are sample commands, not stored credentials for any real service. Run explicit seed first for demo accounts.

```sh
curl -sS http://127.0.0.1:8010/api/auth/login \
  -H 'Content-Type: application/json' \
  -d '{"email":"agent@example.test","password":"LocalDemo!123"}'
# Copy access_token from the response into a temporary shell variable.
TOKEN='<returned-access-token>'
curl -sS http://127.0.0.1:8010/api/tickets \
  -H "Authorization: Bearer $TOKEN"
```

In PowerShell, use `Invoke-RestMethod` or `curl.exe` rather than assuming `curl` is the same executable:

```powershell
$session = Invoke-RestMethod -Method Post -Uri 'http://127.0.0.1:8010/api/auth/login' -ContentType 'application/json' -Body (@{email='agent@example.test';password='LocalDemo!123'} | ConvertTo-Json)
$headers = @{ Authorization = "Bearer $($session.access_token)" }
Invoke-RestMethod -Uri 'http://127.0.0.1:8010/api/tickets' -Headers $headers
```

Do not paste real bearer tokens into tickets/logs or check them into files.

## Ticket representation

Creation/update/list returns the ticket's fields:

`id`, `title`, `description`, `category`, `priority`, `status`, `customer_id`, nullable `assignee_id`, `version`, `created_at`, `updated_at`, `sla_due_at`, nullable `first_response_at`, nullable `resolved_at`.

Detail additionally includes `messages` and `audits`. Message: `id,ticket_id,author_id,body,internal,created_at`. Audit: `id,ticket_id,actor_id,action,created_at`; `ticket_id` can be null for workspace events. Customers receive only non-internal messages and `audits: []`. The original description is a ticket field, not a separately inserted first message.

### Create/list/detail

| Method/path | Access | Behavior |
|---|---|---|
| `POST /api/tickets` | Authenticated | Create own ticket; 201 ticket |
| `GET /api/tickets` | Authenticated, scoped | Page of tickets |
| `GET /api/tickets/{id}` | Authenticated, scoped | Ticket plus authorized messages/audits |

Create body:

```json
{"title":"Invoice needs review","description":"A fictional invoice appears to include a duplicate payment.","category":"billing","priority":"medium"}
```

Title 3–200 characters; description 10–10000. Category defaults `general`; priority defaults `medium`. Server sets current user as customer, initial status `open`, version 1, UTC timestamps and creation-time SLA deadline: urgent +4h, high +8h, medium +24h, low +48h. Creating a ticket as staff still makes that staff user its customer; there is no create-on-behalf field.

List query parameters:

| Parameter | Values/default |
|---|---|
| `search` | Empty default; up to 200 characters; case-insensitive substring of title **or description**, not messages |
| `status`, `category`, `priority` | Optional enum filters |
| `assignee_id` | Optional integer; exact staff ID, no special unassigned sentinel |
| `sort` | `newest` default, `oldest`, `priority` |
| `page` | Integer >=1, default 1 |
| `page_size` | 1–100, default 20 |

Priority order urgent/high/medium/low. ID descending is the secondary sort. List envelope: `{items:[Ticket],total,page,page_size}`. Filtering never bypasses customer ownership. Offset pagination can shift under concurrent inserts.

### Update and concurrency

`PATCH /api/tickets/{id}` accepts a **required** `version >= 1` and optional fields: `title`, `description`, `category`, `priority`, `status`, `assignee_id`. Customers may change only title/description of their own ticket. Staff may change all listed fields. Explicit null is valid only for `assignee_id` (unassign); assigned user must currently be agent/admin.

```json
{"version":1,"assignee_id":2,"status":"in_progress","priority":"high"}
```

The numeric assignee above is illustrative: obtain valid staff IDs from `/api/users/agents`, not by assuming seed order. Read the current ticket version before every write; use the actual response value rather than assuming the example's version.

A pre-check catches stale clients; SQLAlchemy `version_id_col` additionally performs database compare-and-swap to catch overlapping commits. A lost race returns 409 and rolls back both mutation and its audit. A successful write updates `updated_at` and normally advances `version`; do not blindly retry a conflict with an incremented number. Reload, inspect and resubmit intentional changes. Title/description edits are exposed by API; the current ticket UI does not provide a general edit form for them.

Allowed transitions only:

```text
open -> in_progress
in_progress -> pending | resolved
pending -> in_progress | resolved
resolved -> in_progress | closed
closed -> (none)
```

Setting the existing status is allowed. Resolving sets `resolved_at`; returning to `in_progress` clears it. Closing retains the prior resolution time. A closed status is terminal, but the PATCH endpoint does not prohibit other authorized metadata/title changes on closed tickets. Priority updates do **not** recalculate `sla_due_at`.

### Reply/internal note

`POST /api/tickets/{id}/messages` → 201 message.

```json
{"version":2,"body":"We are reviewing this fictional invoice reference.","internal":false}
```

Body 1–10000 characters; internal defaults false. Customers can send only public replies on their own tickets; staff may add internal notes. Closed tickets reject messages with 422. The message, ticket timestamp/version change and audit commit together. First public staff response sets `first_response_at` once; internal notes and customer replies do not. The response is the message, **not** the new ticket version: fetch detail before the next versioned write.

## Knowledge base

| Method/path | Access | Result |
|---|---|---|
| `GET /api/kb` | Authenticated, including customers | Array of all articles, ID ascending |
| `POST /api/kb` | Admin | 201 article |
| `PATCH /api/kb/{id}` | Admin | Updated article; 404 if absent |

Article: `{id,title,content,category}`. Write body requires **all three** `title` (3–200), `content` (10–15000), `category` (category enum). Despite PATCH naming, this is not an arbitrary partial update. There is no delete, article version, publish state or per-customer KB visibility. Frontend search/category filtering is client-side over the returned articles.

## Staff and administration

| Method/path | Access | Result/body |
|---|---|---|
| `GET /api/users/agents` | Staff | Public users with role agent/admin, ID ascending |
| `GET /api/admin/users` | Admin | Array of all public users, ID ascending |
| `PATCH /api/admin/users/{id}` | Admin | Body `{role:"customer"|"agent"|"admin"}`; updated public user |
| `GET /api/admin/audits` | Admin | Newest-first audit page; page default 1, page_size default 30/max 100 |

Role guards: cannot demote self; cannot remove the last admin; cannot make an assigned staff member a customer until their tickets are reassigned (all assigned tickets count, including resolved/closed). PostgreSQL locks the admin set during role changes. Audit is written in the same transaction. There is no user hard deletion/deactivation or account invitation endpoint.

## AI assistance

All endpoints below require staff. Classification and generation are limited; approval is not under that limiter.

| Method/path | Result |
|---|---|
| `GET /api/ai/metrics` | Recorded training report plus `status:"ready"`, configured `provider`, `trusted_local_artifact:true` |
| `POST /api/tickets/{id}/classify` | `{category,confidence,needs_review}`; no required JSON body and **no ticket mutation** |
| `POST /api/tickets/{id}/draft` | 201 persisted draft; no required JSON body; closed ticket rejected |
| `POST /api/tickets/{id}/drafts/{draft_id}/approve` | Approved draft; body `{version:<current-ticket-version>}` only |

Metrics/prediction train from bundled synthetic data if artifacts are missing. `status:"ready"` is not an Ollama health probe. Confidence is the uncalibrated maximum logistic-regression probability; `needs_review` is `confidence < 0.65`. To apply a category, use a separate versioned ticket PATCH.

Generation retrieves up to three current KB articles via TF-IDF/cosine similarity with score >0.04. Input is title plus description, not conversation history. Default `demo` concatenates a template with the top article, or asks for clarification with no sources. Exact provider `ollama` calls local `/api/chat`, timeout 15 seconds; invalid/failing responses produce explicitly simulated `demo-fallback` with warning. No tool execution or external support action occurs.

Draft fields: `id,ticket_id,ticket_version,body,source_snapshot,article_ids,provider,simulated,warning,approved,created_at`. `source_snapshot` is an array of article objects and `article_ids` an integer array in API output (stored as JSON text). The snapshot and body cannot be changed through an API endpoint. Generation writes a draft/audit but does not advance ticket version or send a message.

Approval forbids extra fields: it cannot accept a substituted body or forged sources. It row-locks the draft on PostgreSQL and checks both supplied ticket version and recorded `ticket_version`. Already approved/stale draft → 409; unrelated/missing draft → 404; closed ticket → 422. Successful approval inserts the **stored body** as a public staff message, marks approved, advances ticket version and writes audits in one transaction. Ticket edits or messages invalidate previously generated drafts; KB edits alone do not, because the draft preserves its original sources. Refresh detail after approval for the new version.

No draft list/edit/delete endpoint or autonomous sending exists. Human review is required even when `simulated` is false; source retrieval and a system prompt are not guarantees of factual correctness.

## Analytics semantics

`GET /api/analytics?start=YYYY-MM-DD&end=YYYY-MM-DD` requires staff. Start/end are optional UTC **ticket-creation-date** boundaries, inclusive by date; start after end returns 422. Normally the end is implemented as next midnight exclusive. For `end=9999-12-31`, an inclusive maximum-datetime bound avoids arithmetic overflow.

Response fields:

- `total`: matching tickets.
- `open`: open + in_progress; `pending`: pending; `resolved`: resolved + closed.
- `avg_response_hours`: mean creation→first public staff response, among matching tickets that have one; null if none.
- `avg_resolution_hours`: mean creation→current resolved timestamp, among matching tickets that have one; null if none. Reopening clears that timestamp, so this is not complete resolution-history analytics.
- `sla_compliance`: percentage of eligible tickets resolved by `sla_due_at`; eligible means resolved **or already overdue**. Unresolved not-yet-due tickets are excluded; null if no eligible tickets.
- `category_distribution`: sorted `{name,value}` array.
- `agent_workloads`: sorted `{name,value}` of unresolved/nonclosed tickets, grouped by display name (not unique user ID); missing assignee → `Unassigned`.
- `trends`: sorted `{date,created,resolved}` buckets for matching tickets. Resolution dates can fall outside the selected creation-date range.

Results use current database records and current time, not fixed decorative stats. All bundled analytics are synthetic; calculations are in Python memory rather than an aggregated warehouse/query service.
