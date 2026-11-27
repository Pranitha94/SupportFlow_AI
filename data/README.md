# Synthetic dataset and demo data

## Provenance

`synthetic_scenarios.json` is the checked-in source of truth. Its provenance states:

> Hand-authored fictional support scenarios for this demo. No customer data, no scraped material. Each scenario is an independent group; no template substitutions or train/test variants. Small synthetic evaluation is not a real-world benchmark.

There is **no separate random text generator**. Reproduction means reading this versioned JSON and rerunning `backend.ml`, not claiming independently sourced customer examples. Wording about password recovery, account deletion, invoices, attachments or product services describes fictional requests, not necessarily implemented SupportFlow features.

The file has `provenance` and `rows`. Each row contains:

| Key | Meaning |
|---|---|
| `group` | Independent scenario identifier, e.g. `billing-00` |
| `category` | `account`, `billing`, `general` or `technical` |
| `text` | Short hand-authored English support request |

There are **64 rows / 64 unique groups**, **16 rows per category**. Each group currently has one row. No real customer identity or private conversation is bundled. Demo users use invented `@example.test` addresses. Do not enter real credentials or personal customer material into the demonstration.

## Reproducible split and pipeline

`backend/ml.py` takes the first split from `StratifiedGroupKFold(n_splits=4, shuffle=True, random_state=42)`. It fits only the selected **48 training rows** and evaluates **16 holdout rows**, four per class. Group sets do not overlap. This is **one holdout**, not an average across four folds. Because every present group is unique, grouping mainly establishes the boundary for future related variants; unique IDs alone do not prove semantic independence or absence of author bias.

Pipeline:

1. `TfidfVectorizer(ngram_range=(1,2), sublinear_tf=True)` fitted on training text only.
2. `LogisticRegression(C=4, random_state=42, max_iter=1000)`.
3. Predict holdout labels; calculate accuracy, macro F1, classification report and confusion matrix.
4. Save fixed local `artifacts/classifier.joblib` and `artifacts/model_metrics.json`. A process-local thread lock and OS-owned cross-process file lock serialize initialization, publication and reads. Unique staged files are atomically replaced individually after both writes complete. The two-file pair is not a crash-transactional filesystem operation; artifacts require a local filesystem with working OS locks.

From repository root, after installing pinned Python dependencies:

```sh
.venv/bin/python -m backend.ml
```

Windows: `.venv/Scripts/python.exe -m backend.ml`. Docker: `docker compose exec -T backend python -m backend.ml`. These commands overwrite the local artifacts; do not run them as a read-only inspection. Missing model or metrics also triggers training when prediction/metrics are requested. Do not load untrusted joblib files: joblib deserialization can execute code.

## Recorded result

Source: `artifacts/model_metrics.json` (not an estimated target).

| Measure | Value |
|---|---:|
| Training examples | 48 |
| Holdout examples | 16 |
| Accuracy | 0.9375 |
| Macro F1 | 0.9365079365079365 |
| Review threshold | 0.65 |

| Class | Precision | Recall | F1 | Holdout support |
|---|---:|---:|---:|---:|
| account | 1.0 | 1.0 | 1.0 | 4 |
| billing | 0.8 | 1.0 | 0.8888888888888888 | 4 |
| general | 1.0 | 1.0 | 1.0 | 4 |
| technical | 1.0 | 0.75 | 0.8571428571428571 | 4 |

Confusion matrix: rows = actual, columns = predicted, order `account, billing, general, technical`.

```text
              account billing general technical
account          4       0       0       0
billing          0       4       0       0
general          0       0       4       0
technical        0       1       0       3
```

Holdout groups (full training groups are recorded in the metrics JSON):

- Billing: `billing-00`, `billing-05`, `billing-09`, `billing-13`.
- Account: `account-00`, `account-04`, `account-08`, `account-12`.
- Technical: `technical-00`, `technical-05`, `technical-09`, `technical-15`.
- General: `general-00`, `general-06`, `general-10`, `general-12`.

`predict_proba` maximum is exposed as **uncalibrated model confidence**, not probability that an agent should trust the suggestion. `needs_review` is true below 0.65; this is a hand-set heuristic, not a threshold optimized or calibrated on production data. Classification does not automatically change the ticket or send a reply.

## Database seed is not an evaluation set

`backend.seed` separately creates four fictional accounts and four KB articles, then selects scenario suffixes less than four (`00`–`03`) from each class to create sixteen demo tickets. It adds illustrative timestamps, priorities, states and some public replies. Seed tickets have 24-hour illustrative SLA deadlines, unlike the priority-specific creation API.

The seed reuses source text, including some ML holdout scenarios. Therefore **classifying seeded tickets is a product demonstration, not independent model validation**. Re-running browser journeys also adds invented records. Dashboard totals vary over time and must not be presented as customer traffic or business outcomes.

Seeding requires demo mode, is explicitly invoked **after Alembic migrations**, and checks existing emails/titles before insertion. It does not reset edited roles, passwords, tickets or articles. Never run it against production.

## Limits and responsible extension

Short, balanced, single-author-style English examples omit class imbalance, long conversation history, ambiguous/multi-label issues, multilingual content and distribution drift. The holdout is too small to support a real-world accuracy claim. No calibration study, prospective evaluation, fairness analysis or performance benchmark is recorded.

For a defensible next iteration: collect consented, de-identified, representative tickets; define labeling guidelines and adjudication; group by related incident/customer/template; reserve a later time-based untouched set; report uncertainty and per-class failures; calibrate on separate data; validate review workload and drift. These are proposed improvements, **not implemented capabilities**.
