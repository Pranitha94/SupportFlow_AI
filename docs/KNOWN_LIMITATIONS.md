# Known limitations after the audit

These are intentional boundaries or remaining improvements, not claims of production readiness. See `../AUDIT_REPORT.md` and the actual execution evidence for what was exercised.

## Security and operations

- **Local demo only.** Published fictional passwords/database credentials and the demo JWT fallback are intentional. Non-demo settings reject obvious defaults, but that is not a deployment security certification. Do not publish the demo on the internet.
- **Coarse authorization.** All support staff can access the workspace's tickets/internal notes. Assignment organizes work; it is not a per-agent authorization boundary. There is no tenant/company separation.
- **Token/account lifecycle.** Two-hour JWTs, no server-side logout revocation, refresh tokens, email verification, password reset or MFA. sessionStorage is JavaScript-readable if XSS occurs.
- **Rate limits.** Process-local, IP/path-based and not shared across workers; NAT users share an IP bucket. In-memory key retention and dynamic ticket paths need a bounded/shared limiter before serious public exposure.
- **Logs.** Application events contain method, status, duration and correlation ID, not body/query/exception text. Request-line access logs are disabled. Reverse-proxy infrastructure error logs, retention/redaction, TLS, CSP, backups and secret rotation still require deployment-specific work.
- **Container/runtime maintenance.** Python/npm lockfiles were checked; a full OS-image vulnerability scan and continuous advisory monitoring are not included. Image tags are pinned versions but not immutable digests for every service.
- **API/client warnings.** The updated Starlette TestClient emits a deprecation warning for the currently supported httpx adapter. The wrong-algorithm JWT negative test can emit a SHA384 key-length warning; production tokens use HS256. These are disclosed rather than silently filtered.

## Workflow and data

- Create/read/update exists; **no ticket delete endpoint**. Closed tickets reject new messages/drafts, but metadata edits are not a universal immutable-record policy.
- SLA deadlines are elapsed-hour targets at creation; priority changes do not recalculate them. There is no business calendar or automatic escalation.
- Analytics filter a ticket-creation-date cohort. Resolution trend points can occur outside that creation-date interval. Open tickets without completed response/resolution measurements do not contribute invented durations.
- Seed response/resolution times and statuses are deliberately illustrative synthetic timestamps. The resulting dashboard is a demonstration, not measured customer productivity or service quality.
- Agent workloads currently group by display name: two staff members with identical names can merge into one chart label. Use distinct demo names; grouping by immutable ID is a future correction.
- Analytics, KB retrieval and administration load rows in memory; ticket search is SQL substring matching and uses offset pagination. Some secondary FK lookup indexes are absent. No load/capacity result is claimed.
- Audit/source snapshots are immutable through the exposed application API, not tamper-evident database records. KB edits do not retroactively invalidate existing draft snapshots.
- SQLite is a convenient single-process/local option, not a substitute for PostgreSQL locking/concurrency verification. Dedicated test fixtures destroy application tables and require a disposable `_test` database.

## AI and evaluation

- **64 hand-authored synthetic scenarios**, one 48/16 group-disjoint holdout. Unique group identifiers and train-only vectorizer fitting prevent the implemented split leakage; they do not eliminate author/style bias or establish real-world generalization.
- Accuracy and macro F1 are recomputed values, but the holdout is tiny. No external validation, calibration, hyperparameter search, uncertainty interval or drift monitoring is implemented.
- Confidence is uncalibrated; the review threshold is a fixed heuristic. A flag is not an automatic routing engine or a staffed queue.
- The no-key provider is a **simulated template**. Live Ollama inference was not executed; timeout fallback tests use a controlled provider failure.
- Retrieval is lexical and uses ticket title/description, not the full message history. Prompts cannot guarantee hallucination/prompt-injection resistance; a human must verify every draft. Providers have no tool/action/refund authority.
- File locks assume a shared local filesystem with working OS locking. Model and metric files are individually atomic replacements, not one crash-transactional pair.

## Frontend and engineering

- The major journeys run in Chromium, with a mobile viewport. This does not certify Firefox/WebKit, real devices, screen readers or all WCAG requirements.
- Cross-ticket workspace state is reset by identity. A classification suggestion can still become stale after an edit within the same mounted ticket; it is a suggestion requiring staff review, not an authoritative automatic update.
- Search is not debounced and can send a request per keystroke. Some components retain prior data while refreshing and lack a global notification/error strategy.
- Many original React/TypeScript/CSS files are densely formatted. Component separation exists, but source readability and stricter lint/type conventions deserve improvement. A broad reformat/refactor was deliberately excluded from a correctness-focused fast audit.
- The frontend main bundle exceeds Vite's default 500 kB warning threshold. No startup/interactivity or throughput benchmark was run.
- No attachments, integrations, webhooks, email channel, notification service, queue, tenant model or production operations console are implemented.

## Unexecuted checks

Live Ollama, a public production deployment, load/stress/soak tests, full penetration testing, an OS-container-image CVE scan, a full accessibility audit and every supported operating-system/browser combination were **not executed**. Any clean-clone verification is reported with the exact revision and environment, not generalized to every laptop.
