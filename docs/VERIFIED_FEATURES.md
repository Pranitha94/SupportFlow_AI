# Verified feature inventory

Scope: the local SupportFlow AI portfolio application. This is not a production certification. The final audit execution record is `../artifacts/audit/execution.json`; the audit report identifies the exact acceptance checkpoint. Historical release counts elsewhere are not automatically counts for the audited revision.

| Component / feature | Concrete verification | Boundary |
|---|---|---|
| Registration and login | `test_auth.py`, invalid-token/rate-limit cases in `test_security.py`; customer and mobile browser registration/login | Email ownership, reset, MFA and token revocation are not implemented |
| Customer/agent/admin authorization | Server dependencies and customer ownership filters; cross-customer reads AND writes; customer browser hides staff controls | Staff access is workspace-wide, not restricted to the assigned agent |
| Password protection and JWT checks | Argon2 password hashing; issuer, expiry, required claims and HS256 allowlist tests | Browser token is JavaScript-readable in sessionStorage |
| Ticket create/read/update | API regressions and customer/agent browser journeys | No hard-delete endpoint; not full CRUD if deletion is required |
| Search, filters, sorting and pagination | Added audit regression checks customer scope, priority sorting, two pages, combined filters and page-size validation | Substring search and offset pagination, not a large-scale search system |
| Assignment, reassignment and status changes | Workflow tests; PostgreSQL overlapping update and assignment/demotion race tests; real agent browser actions | No teams, autonomous routing or scheduled escalation |
| Public conversation and internal notes | Staff/customer API assertions and customer re-login in browser journey | No attachments, email delivery or external channel integrations |
| Audit records and concurrency | Ticket version/CAS tests, rollback test, overlapping approvals; admin audit viewer | Transactional but not tamper-evident or append-only DB storage |
| SLA timestamps and analytics | Ticket workflow timestamps, date-filtered API tests and chart/browser controls | Elapsed-hour resolution target, not business-hours SLA or performance guarantee |
| Storage integrity | PostgreSQL FKs; added orphan-row test and SQLite connection-level FK enforcement | Tests create metadata directly; migrations are separately exercised |
| Text classification | Actual retraining in `artifacts/audit/model_evaluation.json`, deterministic/group-disjoint tests, actual category API | One tiny hand-authored synthetic holdout, not production accuracy |
| Confidence/manual review flag | Actual prediction includes confidence and `needs_review`; UI displays the qualification | Uncalibrated probability and fixed heuristic, not a staffed review queue |
| Knowledge base | Admin create/edit, authenticated browsing/search; browser and API verification | No article version/history editor, per-team ACL or document upload |
| AI draft retrieval | TF-IDF/cosine relevance and stored article snapshots; empty-vocabulary regression | Lexical retrieval from title/description, not embeddings or full conversation retrieval |
| Human approval before sending | Immutable server-owned draft body, customer rejection, stale/repeated approval and concurrent approval tests | Human review is still needed for content correctness |
| No-key provider/fallback | Explicit `simulated`/provider/warning fields and visible demo label; controlled timeout fallback test | Simulated template text is not a live LLM result |
| Optional Ollama adapter | Code inspected and failure path tested | **Live inference not executed**; no claim that an installed model works |
| Responsive frontend | Existing desktop/customer/agent/admin/mobile Chromium journeys | No full WCAG certification or cross-browser/mobile-device matrix |
| Ticket workspace isolation | Added real-browser same-route/history regression checks composer, internal flag, workflow fields and prediction reset between tickets | This test does not prove every possible asynchronous interleaving |
| Error responses and privacy-minded logs | Added forced-failure regression validates generic JSON 500, request ID and no synthetic sensitive marker; nginx/Uvicorn request-line access logs disabled | Infrastructure error logs and an internet deployment need separate policy review |
| Dependency hygiene | Recorded before/after npm audit and PyPI version-metadata queries; lockfiles updated; pip compatibility check | Absence of listed advisories is not proof of zero vulnerabilities |
| Reproducible packaging | Fresh-clone Compose/migration/seed/browser acceptance is recorded in the final audit evidence | Docker, ports/subnet, internet/package availability and adequate laptop resources are prerequisites |
| CI | Existing prior remote CI evidence is retained; audit regression is included in workflow | Only a successful run of the exact audited code SHA establishes current remote CI success |

## Deliberately not represented as completed features

Password recovery/MFA, ticket deletion, email/SMS sending, attachments, multi-tenancy, business-hours SLAs, automatic refunds/actions, semantic vector search, production MLOps, production hosting and load-tested capacity are absent. There are no decorative controls standing in for these features.
