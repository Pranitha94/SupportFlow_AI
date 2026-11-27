# Actual audit test, evaluation and reproduction results

**Date:** November 27, 2026. **Audited executable commit:** `6eb8ca7f98ef0db7073f65906531a0a8303744dc`. Later documentation/evidence commits do not imply new executable verification. Baseline before corrections was `d28e7d8b8cd66086e134dbc5c8c10432191a70c4`.

## Final executed results

| Gate | Actual outcome | Evidence |
|---|---|---|
| Entire pytest suite, SQLite | **34 passed, 4 skipped**; two disclosed warnings | Audit execution run 14 |
| Entire pytest suite, PostgreSQL | **38 passed**, no skips; two disclosed warnings | Runs 15 and 23; the latter uses the fresh clone's dedicated test database |
| Added audit API/storage/logging tests | **6 passed** | Run 11; bug fixes have earlier recorded failures, coverage-only additions legitimately started green |
| Frontend TypeScript + production bundle | **Passed**, Vite 6.4.6 | Run 16; also built inside clean-clone Docker |
| Existing real-browser acceptance | **4 journeys passed**: customer, agent, admin/KB/analytics, mobile | Run 20, against clean-clone Compose |
| Added real-browser ticket-identity regression | **1 journey passed** | Run 21; earlier run 7 reproduced unsent text crossing ticket identity |
| Fresh-clone full Compose build/start | **Passed**, all three services healthy | Run 17; newly created `supportflow-audit_pgdata` volume |
| Fresh database migration before seed | Revision **002**, zero users/tickets before seed | Direct PostgreSQL read, recorded in `reproduction.json` |
| Explicit seed, repeated twice | **Passed**; 4 fictional users, 16 tickets, 4 articles after both runs | Runs 18–19 and direct PostgreSQL count readback |
| Dedicated migration cycle | **Passed**: upgrade, seed twice, downgrade base, upgrade | Run 22, inside the Linux backend container on `supportflow_audit_test` |
| Normal deployed logging/privacy probe | **Passed**: HTTP 200, correlated request ID present, unique synthetic query absent from actual nginx/backend logs | Run 24 and `deployed_log_probe.json` |
| pip dependency compatibility | **No broken requirements** | Run 13 |
| npm advisory audit | **0 reported vulnerabilities** after updates | `dependency_final.json`; baseline reported four high-severity package entries |
| Python package advisory metadata | **46 pinned versions checked; no unwithdrawn advisories returned; zero lookup failures** | `dependency_final.json`, queried from PyPI version JSON |
| Independent complete source review | **Passed**, no remaining critical/high blockers | `independent_review.json`; frozen 74-file source/config/test snapshot |
| ML evaluation | Actual retraining reproduced the values below | Run 12 and `model_evaluation.json` |

Machine-readable commands, environments, return codes and log references: [execution.json](../artifacts/audit/execution.json). Raw local logs are ignored under `artifacts/logs/audit/`; result metadata, scans, evaluation and screenshots are delivered under `artifacts/audit/`.

## Reproduction boundary — exactly what was and was not cloned

1. A separate working copy was cloned from `https://github.com/Pranitha94/SupportFlow_AI.git` at the published baseline.
2. The configured Git credential helper subsequently hung during attempts to push the reviewed corrections. The exact local audit commit `6eb8ca7` was therefore fetched into that clone from the local Git repository and checked out detached. Its working tree was clean before execution. **This is not a claim that the audited commit was downloaded from GitHub.**
3. The original Compose stack was stopped without removing its database volume. The clean clone used its **unmodified committed Compose file**, with only `-p supportflow-audit` to isolate the project/network and genuinely new database volume; no source, dependency, environment or port workaround was applied to make startup succeed.
4. The README's Docker build/wait/explicit-seed path succeeded. Missing tables were not manually precreated; migrations ran on container startup. The pre-seed database really had zero users and zero tickets.
5. Docker installed the committed Python and npm lockfiles. Host pytest/Playwright drivers reused the selected Python 3.11 project virtualenv; no separate pristine Windows virtualenv or every-OS matrix is claimed. Backend migration/seed commands ran in the Linux container.
6. Actual browser journeys used the running nginx/FastAPI/PostgreSQL stack, not fake endpoints. They intentionally created synthetic records. Fresh screenshots are in `artifacts/audit/screenshots/`.
7. After evidence capture, the disposable audit stack/database volume and temporary clone were removed; the original local stack was rebuilt using the corrected source and its retained demo database.

[reproduction.json](../artifacts/audit/reproduction.json) records the exact source, initial counts, commands, isolation choices and toolchain boundary. To repeat the standard local demo from an obtained checkout:

```sh
docker compose up --build -d --wait --wait-timeout 180
docker compose exec -T backend python -m backend.seed
```

**Publication follow-up:** the audited changes were subsequently pushed to GitHub main at `2c0c5199957aec39e73eed9af16e74e421ba9e1d`, and the remote ref was read back and matched. The earlier reproduction test still used the disclosed local fetch; publication does not retroactively change that provenance. See `../artifacts/audit/publication.json` for this later checkpoint.

## ML values actually recomputed

- Training rows: **48**; holdout rows: **16**, with disjoint scenario group sets.
- Accuracy: **0.9375**; macro F1: **0.9365079365079365**.
- Label order: account, billing, general, technical.
- Confusion matrix: `[[4,0,0,0],[0,4,0,0],[0,0,4,0],[0,1,0,3]]`.
- One technical holdout example was predicted as billing. All per-class metrics and group identifiers are preserved in `model_evaluation.json`.

These are computed results on **small hand-authored synthetic data**, not customer-ticket accuracy, production improvement or a cross-validation average. The seed fixture deliberately sets illustrative statuses/timestamps; dashboard statistics about those records are not business-performance evidence.

## Warnings and non-executed checks

- Updated Starlette emits a deprecation warning for the still-functioning httpx TestClient adapter. The intentional wrong-HS384-algorithm negative test warns about the short key for that rejected algorithm; the application signs HS256 tokens. Neither warning was hidden.
- The host's npm 12.0.2 warns that Node 24.13.0 is outside its supported version range. The host build still completed; the independent Docker Node/npm build also completed. No global user toolchain was silently changed.
- The frontend's main bundle is approximately **688 kB minified / 200 kB gzip**, above Vite's warning threshold. This is bundle size, not an application speed benchmark.
- Advisory scans report database knowledge at query time. They do not establish actual exploitation, audit all OS/container packages, or prove zero unknown vulnerabilities.
- Live Ollama, cloud/production deployment, load/stress/soak testing, full penetration testing, all accessibility requirements and a cross-browser/real-device matrix were **not executed**.
- The two-minute script has eight contiguous segments totaling 120 seconds. It was structurally checked, **not live-rehearsed or timed as a performance claim**.
- **Historical publication blocker, now resolved:** earlier credential-helper/push probes hung and were bounded/stopped. A later PTY-backed authenticated push succeeded and was verified on GitHub. Run `46010092038` was in progress when checked; its success is not yet claimed. Prior successful run `45930070457` belongs to old commit `a8283e1`, not to `6eb8ca7`. No remote-green claim is made for this audit revision.

## Baseline and corrective evidence

The fresh baseline before changes passed 32 PostgreSQL tests and 28 SQLite tests with four skips. Recorded failures then demonstrated SQLite orphan acceptance, plain-text uncorrelated unexpected 500s, missing deployment log controls, and cross-ticket composer retention. Dependency metadata supplied the separate evidence for version updates. This distinguishes repaired behavior from newly added coverage and from checks that were merely inspected.
