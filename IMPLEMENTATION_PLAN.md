# Implementation plan

## Architecture and acceptance gates
- Backend: FastAPI + SQLAlchemy + Alembic. PostgreSQL is the deployment database; explicitly configured SQLite supports laptop quickstart and isolated tests.
- Frontend: React/TypeScript/Vite/Tailwind, API-backed role-aware operational console.
- AI: synthetic-ticket TF-IDF/Logistic Regression baseline with group-disjoint evaluation; retrieval-grounded demo/Ollama drafts requiring approval.

## Ordered milestones
1. **MVP foundation:** authentication, customer-scoped tickets, staff authorization, conversation, assignments, transition graph and version conflicts. Gate: executable API tests including negative authorization cases.
2. **Workflow completeness:** audit transactions, SLA tracking, knowledge base, admin roles, date-filtered analytics. Gate: backend regression/integration tests.
3. **AI:** train and evaluate independent scenario groups, confidence review; draft retrieval/provider failure/human approval. Gate: reproducible measured report and tests. No model work before milestone 1 backend acceptance.
4. **Frontend:** login/registration, dashboard, inbox/create/detail, AI panel, KB, analytics and admin. Gate: typecheck/build and browser journeys against actual API.
5. **Reproducibility:** migrations, seed, Docker Compose, CI, architecture/ER/API/interview documentation, screenshots. Gate: run complete app, PostgreSQL tests, Playwright, secret/security review.
6. **Publish:** commit reviewed task-owned files and push to supplied repository; verify remote commit and CI separately.

## Delivery constraints
Only local synthetic demo data. No real customer data or paid API required. Never claim configured-but-unexecuted Docker/CI as verified. Resume claims use measured evidence only. Remaining limitations are documented explicitly.

## Shared API contract
API prefix `/api`. JSON login POST `/api/auth/login` {email,password} returns {access_token,token_type,user}; registration {name,email,password}; user {id,name,email,role}. GET `/api/auth/me`.
Ticket fields: id,title,description,category,priority,status,customer_id,assignee_id,version,created_at,updated_at,sla_due_at,first_response_at,resolved_at. POST `/api/tickets` {title,description,category,priority}. GET list query search,status,category,priority,assignee_id,sort,page,page_size returns {items,total,page,page_size}. GET `/api/tickets/{id}` returns ticket with messages and audits; PATCH {version,...mutable fields}. Message POST `/api/tickets/{id}/messages` {body,internal,version}. Statuses open,in_progress,pending,resolved,closed; priorities low,medium,high,urgent; categories billing,technical,account,general. Role strings customer,agent,admin. Dates ISO UTC. Staff list GET `/api/users/agents`. GET `/api/admin/users`, PATCH `/api/admin/users/{id}` {role}; GET `/api/admin/audits` returns paginated records.
KB GET `/api/kb` returns array {id,title,content,category}; POST and PATCH for admin. Analytics GET `/api/analytics?start=YYYY-MM-DD&end=YYYY-MM-DD` returns {open,pending,resolved,total,avg_response_hours,avg_resolution_hours,sla_compliance,category_distribution:[{name,value}],agent_workloads:[{name,value}],trends:[{date,created,resolved}]}.
AI POST `/api/tickets/{id}/classify` returns {category,confidence,needs_review}; POST `/api/tickets/{id}/draft` returns {id,body,provider,simulated,article_ids,approved,warning}; POST `/api/tickets/{id}/drafts/{draft_id}/approve` {version} posts approved message. GET `/api/ai/metrics` real report.
Errors {error:{code,message,details?}}. Bearer Authorization. Frontend base `/api`, Vite proxies backend http://127.0.0.1:8000. Health `/api/health`.
