# Demo walkthrough

> **Verification:** Local acceptance and independent source review passed. This is a portfolio demo, not production certification. See the verification record for exact results and remote CI status.

## Before presenting

Use a local demo database only. The walkthrough creates/updates fictional records. No real customer information, passwords, API tokens or card details belong in tickets. The supported-product instructions in the KB are fictional; this application does not itself execute billing/refund/account recovery actions.

From repository root:

```sh
docker compose up --build -d --wait --wait-timeout 180
docker compose exec -T backend python -m backend.seed
docker compose ps
```

The same commands work in PowerShell. Open `http://127.0.0.1:5173`. Backend health is `http://127.0.0.1:8010/api/health`. Migrations run at container startup before the explicit seed. Detailed host/SQLite startup is in [README](../README.md).

All local seeded accounts use `LocalDemo!123`: `customer@example.test`, `other@example.test`, `agent@example.test`, `admin@example.test`. They are public demo credentials, not a deployment configuration. Seed is idempotent but does not reset existing modifications, so prior walkthroughs may leave extra tickets/articles/audits and different totals. Do not promise fixed dashboard counts.

Suggested opening statement:

> “This is a local portfolio support workspace with fictional data. The default reply provider is visibly simulated. I will show the real ticket workflow, backend permissions, a small synthetic category baseline, and a human approval gate—not autonomous customer support.”

## 1. Customer conversation

1. Sign in as `customer@example.test`. Open **New ticket**.
2. Subject: `Fictional invoice review for demo`.
3. Description: `This fictional invoice appears to show a duplicate subscription payment. Please review the invoice reference; no real payment information is included.`
4. Select category **billing** and a priority, then **Create ticket**.
5. Point out stored category/status and SLA context. Copy the detail page URL for the next account.
6. Send a public reply: `Additional fictional context: the two entries have the same invoice date.`
7. Explain that the AI panel, assignment/status controls and admin navigation are unavailable to customers. This is not just a visual restriction; server dependencies enforce it.
8. Sign out.

Expected: a real persisted ticket and message, not a static mock. A fresh `other@example.test` customer should not see this ticket. If showing that isolation, sign in as the other account and visit the copied URL: expect a not-found error rather than another customer's details. Return to the agent account next.

## 2. Agent ownership and internal context

1. Sign in as `agent@example.test` and open the saved ticket URL (or search its subject in the inbox).
2. Assign **Alex Demo**, set status **in_progress**, and click **Update workflow**.
3. Check **Internal note**; enter `Private fictional investigation note: compare the two invoice references.` and **Add internal note**.
4. Explain that internal notes are persisted but omitted from the customer's detail response, and do not count as a first public response.
5. Demonstrate one valid status transition such as `in_progress -> pending`, then return to `in_progress` if desired. The UI offers allowed next states; backend rejects invalid transitions independently.

Do workflow edits **before** generating the draft below, because ticket changes invalidate a previously generated draft.

## 3. Classification and review-first drafting

1. Click **Classify ticket**. Show category, uncalibrated confidence and review guidance. The exact prediction is model-derived; do not promise a particular confidence value.
2. Explain the distinction between **Classify ticket** (read-only suggestion) and **Apply category** (versioned staff update). Applying after a draft would invalidate it.
3. Click **Generate draft**. Point out **SIMULATED DEMO**, warning text, the stored draft and any retrieved KB source titles. If no article is relevant, the draft asks for clarification instead.
4. Read the draft and sources before sending. Explain that this provider uses a template plus relevant KB text, not a verified live LLM.
5. Click **Approve & send** once. Show the public reply in the conversation. Approval sends the stored draft body, not a client-submitted replacement, and advances ticket version.
6. Explain that repeated or stale approvals return 409; the application never sends a generated draft automatically. Drafts are not editable in the copilot panel; use a manual reply for different wording.

Suggested ML explanation:

> “The classifier is TF-IDF plus logistic regression. Its recorded 0.9375 accuracy and 0.9365079365079365 macro F1 come from only 16 held-out synthetic scenarios after training on 48. Seeded tickets reuse scenario text, so this UI demonstration is not an independent model evaluation.”

Optional conflict demonstration: open the same ticket in two tabs. Make a workflow/message change in one, then try a versioned action from the stale other tab. Explain the 409 and refresh before retrying. Do not imply every read auto-refreshes: this is request/reload-driven UI, not live push.

## 4. Return to the customer

Sign out and sign in as `customer@example.test`. Open the same ticket. Confirm the public reply appears and the private internal note does not. A public draft approval is a stored conversation message, not an outbound email. Do not claim email integration.

## 5. Knowledge, analytics and administrator controls

Sign in as `admin@example.test`:

1. **Knowledge base**: search `invoice`, use category filters, open an article. Create a clearly fictional article with at least a three-character title and ten-character content; edit it and save. Customers/agents can browse, but only admin can create/edit.
2. **Overview**: show API-derived counts/charts. Clearly identify synthetic demo records; first-response/SLA values are illustrative, not production outcomes.
3. **Analytics**: choose an explicit UTC creation-date range and **Apply dates**. Use a range outside existing data (for example `2099-01-01` through `2099-01-31`) to show zero/empty results, then **All time**. Toggle a chart series if desired. Null averages display as not yet measured, not fabricated zeros.
4. **Administration / Team & access**: optionally change the otherwise unassigned `other@example.test` to agent, then restore customer. Do not demote yourself or a staff user with assigned tickets. Explain that role checks use current database roles on the next request.
5. **Audit log**: show recorded role, KB, workflow and message actions. It is a transactionally recorded event list, not a tamper-proof compliance ledger.

## 6. Mobile view

Use a narrow browser viewport (the automation uses 390×844). Show the mobile navigation and KB search. With a customer session, verify admin/analytics navigation is absent. If demonstrating registration, use a new invented `@example.test` address; registration always creates a customer. Narrow-viewport browser coverage is not proof across all physical phones or assistive technologies.

## Existing screenshots and evidence

- [Inbox](../artifacts/screenshots/inbox.png)
- [Customer conversation](../artifacts/screenshots/customer-ticket.png)
- [Agent AI review](../artifacts/screenshots/agent-ai-review.png)
- [Dashboard](../artifacts/screenshots/dashboard.png)
- [Knowledge](../artifacts/screenshots/knowledge.png)
- [Administration](../artifacts/screenshots/administration.png)
- [Mobile knowledge](../artifacts/screenshots/mobile-knowledge.png)

The worker execution log records four passing real Chromium journeys covering customer, agent, admin/KB/analytics and mobile registration/navigation, against real APIs. Consult [verification](verification.md) for reviewed execution details and `artifacts/verification.json` for raw command history, including intermediate failures. Remote acceptance run `45930070457` passed for commit `a8283e1` on Ubuntu 24.04; the exact job/step conclusions are in `../artifacts/github_ci.json`. No live Ollama run or production deployment is claimed.

To intentionally rerun browser acceptance after installing Python dependencies/browser (it writes screenshots and demo records):

```sh
.venv/bin/python -m playwright install chromium
.venv/bin/python e2e/journey.py
```

Windows: `.venv/Scripts/python.exe` instead of `.venv/bin/python`. `APP_URL` can override the default app address. This documentation task does not execute those journeys again.

## Honest answers during the demo

| Question | Answer |
|---|---|
| Is the model trained on customer tickets? | No, 64 hand-authored synthetic scenarios only. |
| Is the reply a real model response? | Default demo is simulated; optional Ollama code exists but live execution is unverified. |
| Can it automatically refund or reset an account? | No tools, payments, account recovery actions or automatic sending. |
| Are these business KPIs? | Calculations over fictional seeded/current local records only. |
| Is this production-ready? | No; security, data, scale, retention and operational hardening remain. |
| Is ticket delete implemented? | No hard-delete or soft-delete endpoint. Closed is a terminal status, not deletion. |

## Recovery and cleanup

- Empty workspace/login fails: confirm stack health, then explicitly seed. Re-running seed does not reset changed account passwords or roles.
- Ports occupied: stop the competing local process/stack, or deliberately override published API port. Frontend stays 5173; local Vite's configured API proxy is 8010.
- 409 during edits/approval: refresh detail, inspect the current state, regenerate a stale draft if needed. Do not silently force overwrites.
- Ollama warning: default back to demo for an offline presentation; `demo-fallback` is intentionally explicit. A metrics endpoint reporting ready does not prove provider connectivity.
- Stop with `docker compose down` (database preserved). Only use `docker compose down -v` for an intentional destructive local reset; restart and seed afterward. There is no in-app delete/reset feature.
