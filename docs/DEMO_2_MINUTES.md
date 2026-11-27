# SupportFlow AI: two-minute local demo

This script covers 0–120 seconds of presentation, not installation time or a measured latency guarantee. Rehearse once on the running local stack. It creates a fictional ticket, note and public reply; use a disposable demo environment, never real customer data.

## Preparation before the timer

From the repository root, with Docker and Compose available:

```sh
docker compose up --build -d --wait --wait-timeout 180
docker compose exec -T backend python -m backend.seed
docker compose ps
```

Open `http://127.0.0.1:5173`; backend database health is `http://127.0.0.1:8010/api/health`. Container startup applies migrations before serving. Seed is explicit, requires demo mode and does not reset existing modifications. If using an existing host setup, follow the [README](../README.md) rather than starting competing servers on the same ports. These instructions are preparation, not a claim this document reran the app.

Use the default simulated demo provider; no external service, API key or live model is needed. If you previously customized Ollama, restore the backend's demo provider configuration and restart it before rehearsal. Confirm the generated panel actually says SIMULATED DEMO; do not label an unexpected provider as verified.

### Fictional accounts, local use only

| Account | Role | Public local-demo password | Use |
|---|---|---|---|
| `customer@example.test` | customer | `LocalDemo!123` | Create the ticket and view the final reply. |
| `agent@example.test` | agent | `LocalDemo!123` | Update workflow, add note and approve draft. |
| `other@example.test` | customer | `LocalDemo!123` | Optional ownership check outside the timed demo. |
| `admin@example.test` | admin | `LocalDemo!123` | Optional KB/audit tour outside the timed demo. |

1. Prepare two independent browser sessions/profiles: Customer and Agent. Sign each in before the timer. Do not assume duplicated tabs have independent authentication; tokens live in sessionStorage. Keep the customer at New ticket and the agent at the inbox.
2. Rehearse classification/generation on a separate non-closed fictional ticket to allow missing local classifier artifacts to initialize. It remains a demo, not fresh holdout evaluation. Discard the rehearsal draft without approving it.
3. Keep these exact inputs ready to paste into the customer form:
   - Subject: `Fictional invoice review for two-minute demo`
   - Description: `This fictional invoice appears to show a duplicate subscription payment. Please review the invoice reference. No real payment information is included.`
   - Category: billing; priority: medium.
4. Keep this internal note ready: `Private fictional investigation note: compare the two invoice references.`
5. Know where the workflow controls, Internal note checkbox and AI copilot are; arrange browser windows for quick switching. Leave the customer's ticket page open after creation and copy its URL for the agent. There is no need to guess a ticket ID.
6. Check the source article and generated template during rehearsal. The timed review is still real: if a draft is unsafe or unsupported, do not approve it merely to finish the script.

Existing seed records may have changed after earlier runs. Never promise a fixed dashboard total, ticket ID, category confidence or exact retrieved-source count. Do not reset a database simply to match presentation numbers.

## Timed actions and narration

| Seconds | Duration | Practical action | Say |
|---|---:|---|---|
| 0–10 | 10 s | Show the prepared customer New ticket form. | "SupportFlow is a local support-workflow portfolio project. All records here are fictional. Reply generation is simulated, not a verified live LLM." |
| 10–30 | 20 s | Paste the prepared subject/description, choose billing and medium, then Create ticket. Copy the resulting detail URL. | "The customer creates a real stored ticket. The backend sets ownership and an elapsed-hour SLA target. Closing a ticket later is not deletion." |
| 30–45 | 15 s | Switch to Agent, open the copied URL, assign Alex Demo, choose in_progress and click Update workflow. | "Staff manage assignment and valid status changes. Versioned writes reject conflicting edits rather than silently overwriting another agent." |
| 45–60 | 15 s | Select Internal note, paste the prepared note and click Add internal note. | "This investigation note is stored for staff. The customer's API response omits it; hiding a browser element is not the authorization control." |
| 60–75 | 15 s | Click Classify ticket; show suggestion and review guidance. Do not click Apply category in this short version. | "TF-IDF and logistic regression suggest a category. Confidence is uncalibrated. Classification itself changes nothing; applying it is a separate staff action." |
| 75–95 | 20 s | Click Generate draft. Point to SIMULATED DEMO, warning and source titles. Read the draft and inspect the supplied guidance. | "Retrieval matches KB words, not vector embeddings. This template and its sources are saved for review. Generation has not sent a reply." |
| 95–110 | 15 s | Only if the reviewed text is suitable, click Approve & send once. Show the resulting public conversation message. | "Approval sends the server-stored draft. Ticket changes invalidate old drafts, and stale or repeated approval is rejected. This stores an in-app message, not an email." |
| 110–120 | 10 s | Switch back to Customer and reload the same detail URL. Point to the public reply and absence of the staff note. | "The customer sees the reply, not the note. This demonstrates workflow and permissions, not production scale, customer savings or proven model quality." |

Make all workflow/category changes before generating a draft. Changing the ticket afterward makes the draft stale. There is no editable AI-draft field; compose a manual reply if you need different wording.

## If the live screen differs

- A 409 means another write changed the ticket or invalidated the draft: reload, inspect the current state and regenerate when needed. Do not force a stale version or pretend an error is a success.
- A source mismatch or unsafe reply means do not approve. Say that the review gate caught unsuitable content and show the stored draft instead. Finishing the timer is less important than truthful behavior.
- Login or seed trouble: stop the timed demo and check stack health/account state. Re-running seed does not reset changed passwords/roles. Never show tokens, private credentials or real personal data while troubleshooting.
- If the local app is unavailable, use the [captured agent review](../artifacts/screenshots/agent-ai-review.png) and [customer conversation](../artifacts/screenshots/customer-ticket.png), explicitly labeled recorded screenshots. Do not narrate them as a successful live run.

## Short answers after the timer

- ML evidence: 48 training and 16 group-disjoint synthetic holdout scenarios; recorded accuracy 0.9375, macro F1 0.9365079365079365. This is one small synthetic holdout, not customer-ticket accuracy. Seeded examples are not independent evaluation.
- AI boundary: default templates are simulated. Optional Ollama integration exists but live execution is unverified; provider failures produce a labeled simulated fallback. No refunds, account changes, email delivery or autonomous tools are implemented.
- Engineering evidence: use [verification](verification.md) for exact executed commands and commit boundaries. This script claims no fresh test totals, production deployment or load benchmark.
- Longer tour: [full walkthrough](demo.md) covers admin knowledge editing, analytics, access checks and mobile navigation. [Interview questions](INTERVIEW_QUESTIONS.md) explain the implementation.

Stop the local stack with `docker compose down` when finished; the database volume remains. Do not add `-v` unless you intentionally want to destroy the local demo database. There is no in-app reset/delete tool.
