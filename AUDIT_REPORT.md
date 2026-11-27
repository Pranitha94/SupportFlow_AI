# SupportFlow AI — independent engineering audit

**Audit scope:** the complete portfolio application, including API/authentication, ticket workflows, database/migrations, ML and draft providers, frontend, tests, deployment and documentation. Baseline: `d28e7d8b8cd66086e134dbc5c8c10432191a70c4`. All exercised records are fictional. This report is **not a production-readiness certification or full penetration test**.

**Acceptance checkpoint:** local source review and integrated acceptance passed for executable commit `6eb8ca7`: 38 PostgreSQL tests, 34 SQLite tests with four PostgreSQL-only skips, production builds, fresh-database migration/seed and five real-browser journeys. Publication subsequently succeeded to GitHub main at `2c0c519`, verified by remote-ref readback. Acceptance run `46010092038` is in progress; current remote CI success is not yet claimed. The earlier clone-test provenance remains unchanged.

## 1. Executive assessment

This is a working modular-monolith portfolio project, not a static UI mock: the browser calls real FastAPI endpoints, tickets/messages/audits persist, customer ownership is enforced server-side, and AI replies require explicit approval. PostgreSQL concurrency and negative authorization tests go beyond a basic CRUD demo.

The audit also found real defects that the previous green suite missed: outdated dependencies with published advisories, conversation state surviving a change of ticket identity, SQLite accepting orphaned conversation rows, and incomplete failure/log privacy handling. Fixes were driven by recorded failures or dependency-scan evidence, not by invented outcomes.

The baseline audit rerun passed **32 PostgreSQL tests** and **28 SQLite tests with four PostgreSQL-only skips**. These are baseline counts, not a claim about the final expanded suite. The final results section is authoritative.

## 2. Findings and disposition

| ID | Priority | Finding / actual consequence | Disposition |
|---|---|---|---|
| A01 | High | Locked frontend dependencies produced four high-severity npm package entries, including transitive router findings. PyPI version metadata listed advisories for PyJWT, Starlette and pytest. Exact applicability varies: this app does not use every affected SSR/JWKS/static-file feature. | Updated compatible pinned packages and lockfiles. Final npm audit reports zero entries; all 46 pinned Python-version queries return no unwithdrawn advisories, with no lookup failures. This is advisory hygiene, not proof of exploitability or absence of unknown defects. |
| A02 | High, data integrity | Real Chromium history navigation from ticket A to B retained A's unsent reply, internal-note selection and other workspace state. A staff member could unintentionally act on the wrong conversation. | Reproduced with real APIs in `e2e/audit_regressions.py`; keyed the complete ticket workspace by route identity. Final browser regression must pass against the rebuilt application. |
| A03 | Medium, storage integrity | SQLite did not enable foreign keys and accepted a Message whose ticket and author did not exist. PostgreSQL already rejected it. | Failing storage regression followed by `PRAGMA foreign_keys=ON` on every SQLite connection; targeted regression passes. |
| A04 | High privacy risk / medium observability | Default Uvicorn/nginx request-line logs include URL queries; searches can contain personal data. Unexpected failures also bypassed correlation/logging and returned plain-text 500s despite the documented error convention. The app INFO logger was not explicitly enabled. | Disabled request-line access logs, enabled content-free structured app events, added safe generic JSON 500 and correlation ID on failures. A controlled-failure regression asserts no synthetic sensitive marker in logs/body. Infrastructure error-log policy remains a deployment limitation. |
| A05 | Medium, truthful UI | Ticket detail claimed sharing only with assigned support, while backend authorization intentionally permits all workspace staff. | Corrected UI copy; assignment is explicitly not an authorization boundary. |
| A06 | Medium, test coverage | Existing tests did not check actual search/sort/pagination scope, cross-customer writes, or closed-message/draft refusal. | Added coverage-only tests. Their initial passing results are labeled coverage, not fabricated RED/GREEN fixes. |
| A07 | Medium, remaining | Analytics workloads group by display name, so identical staff names merge. Analytics/KB/admin operations are memory-based and some secondary lookup indexes are missing. | Documented, not hidden. No scale/performance guarantee; group by immutable IDs and optimize measured queries in a follow-up. |
| A08 | Medium, remaining | A suggestion can become stale after edits within the same mounted ticket; the generic resource hook does not cancel network requests, and search is not debounced. | Cross-ticket state is fixed; remaining within-ticket/refresh UX limits are disclosed. Suggestions remain manual, and backend version checks still protect writes. |
| A09 | Medium, remaining | JWT revocation/account recovery/MFA, tenant isolation, distributed/bounded abuse controls and complete infrastructure hardening are absent. | Explicit local-demo boundaries; do not expose the published demo to the internet or claim production readiness. |
| A10 | Medium/low, remaining | Several original TSX/CSS files are densely formatted; routes mix persistence and business rules; frontend bundle exceeds Vite's warning threshold. | Maintainability/scaling debt documented. A broad rewrite or formatting-only churn was excluded from this focused audit. |

## 3. Verification method and actual evidence

- Source/configuration review and static candidate scanning, plus an independent read-only reviewer of the frozen application and corrections. Source is treated as data, not instructions.
- All available pytest tests in disposable SQLite and dedicated PostgreSQL databases; overlap tests use PostgreSQL, not a SQLite approximation.
- TypeScript and a real Vite production build. Existing real browser journeys plus the added ticket-identity regression; no mocked backend in browser acceptance.
- Actual local ML retraining, with train/holdout group disjointness asserted. Actual npm/PyPI advisory queries and pip dependency compatibility checks.
- Fresh-clone Compose startup and explicit seed with an isolated fresh database volume; migration and first-run evidence must not come from an already populated demo.
- Structured machine-readable execution history in `artifacts/audit/execution.json`; raw command logs remain local under ignored `artifacts/logs/audit/`.

The previous audit attempt was paused; one earlier independent backend worker was blocked by its provider and another was interrupted. Those attempts are **not counted as completed reviews**. The replacement review and parent executions are reported separately.

### Final test / reproduction results

See [actual results](docs/ACTUAL_RESULTS.md) for the settled counts, exact revision, commands, environment, warnings, clean-clone result and any unavailable checks. Intermediate failures remain in the execution record; a failed/skipped/unexecuted gate is never relabeled a pass.

## 4. Metrics and hardcoding audit

Actual audit retraining produced accuracy **0.9375** and macro F1 **0.9365079365079365**, on **48 training / 16 holdout scenarios**. The confusion matrix is `[[4,0,0,0],[0,4,0,0],[0,0,4,0],[0,1,0,3]]`, in account/billing/general/technical order. `artifacts/audit/model_evaluation.json` preserves per-class scores, groups and provenance.

These values are computed, not hardcoded API statistics. However, the data is deliberately tiny and hand-authored, each scenario group currently contains one row, and the split is one holdout—not a cross-validation mean or real customer benchmark. Seeded UI examples reuse this material and are not independent evaluation.

Seed users, tickets, statuses and response/resolution timestamps **are intentionally fabricated demo fixtures**, labeled fictional/synthetic. Therefore dashboard numbers are real SQL-derived values about synthetic records, not evidence of customer adoption or improved service. Default response generation **is explicitly simulated template assembly**. It must never be described as a verified live LLM result.

No throughput, latency improvement, time savings, revenue, client experience, public deployment or production capacity claim is established.

## 5. Architecture and professional hiring assessment

**Positive evidence:** ownership and role checks are on the server; writes and audit records share transactions; optimistic ticket versioning and overlapping-request tests demonstrate concurrency reasoning; draft approval stores and sends the server-owned text; deterministic ML evaluation and candid synthetic-data qualifications demonstrate engineering honesty. Docker/CI/docs and browser acceptance support reproducibility.

**Concerns to discuss in an interview:** explain why route handlers still mix SQL and business rules; demonstrate the exact source/identity lifetime of React state; explain the difference between process locks, DB row locks and optimistic versioning; distinguish request validation from stored-data integrity; recognize dependency maintenance and observability as continuing work. Dense source formatting and broad exception fallback in provider handling need stronger maintainability/diagnostic conventions.

**Hiring conclusion:** credible entry-level full-stack/backend/AI-integration portfolio work when the developer can explain and modify these rules and tests. It is not evidence of senior production ownership, autonomous customer service, ML research rigor or a proven enterprise deployment. Assisted development should be disclosed when relevant. A professional assessment would include a small live change and a failing-test exercise, not only a rehearsed demo.

## 6. Requested deliverables

1. This `AUDIT_REPORT.md`.
2. [Verified features](docs/VERIFIED_FEATURES.md).
3. [Actual tests/evaluation/reproduction results](docs/ACTUAL_RESULTS.md) and machine-readable evidence under `artifacts/audit/`.
4. [Known limitations and unexecuted checks](docs/KNOWN_LIMITATIONS.md).
5. [Final evidence-grounded resume bullets](RESUME_BULLETS.md).
6. [32 project-specific questions with understandable answers](docs/INTERVIEW_QUESTIONS.md).
7. [Two-minute timed demo script](docs/DEMO_2_MINUTES.md); structural timing is 120 seconds, not a live speed guarantee.
8. [Beginner guide to every major component](docs/BEGINNER_GUIDE.md).

Historical release evidence under `artifacts/` and `docs/verification.md` remains clearly distinguished from the current audit. No real secret was found by the candidate scan; the fixed demo JWT value/passwords are intentional local-only examples guarded by non-demo settings, not production secrets.
