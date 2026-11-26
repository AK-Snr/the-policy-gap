# Phase 2–11 release reconciliation — 26 November 2026

Audited GitHub baseline: `bd4ea4817a1e7d8446c497112bd6c3e10cd093b9` (Strengthen monetary identification and validate named futures signals).

This is a repository evidence audit, not a new model run or institutional certification. The conversation's 12-stage roadmap and the authoritative master mandate's 10-stage roadmap are different. The table maps them without changing the original protocol or frozen experiment.

| Conversation phase | Master mandate section | Public-data release status | Evidence |
|---|---|---|---|
| 2 Data acquisition | 72 | Delivered, source access/chronology limits | data/metadata/manifest.json; data/metadata/completion/manifest.json; src/policy_gap/completion_data.py; src/policy_gap/realtime_gdp.py |
| 3 Nowcasting | 73 | Delivered, mixed forecast skill | src/policy_gap/macro_lab.py; outputs/completion/tables/macro_lab_scores.csv |
| 4 Regimes | 74 | Delivered, illustrative | outputs/completion/tables/regime_transitions.csv; src/policy_gap/behaviour.py |
| 5 Reaction function | 74 | Delivered, secondary evaluation | outputs/completion/tables/expanded_scores.csv; outputs/tables/mpc_holdout_metrics.csv |
| 6 Optimal policy | 74 | Delivered, calibrated scenario, not unique optimum | src/policy_gap/normative_lab.py; outputs/completion/tables/normative_loss_sensitivity.csv |
| 7 Market expectations | 75 | Delivered, fitted/reference curve grade | outputs/completion/tables/calendar_three_paths.csv; outputs/tables/ois_interval_forwards.csv |
| 8 Fixed income | 76 | Delivered, no-trade result | src/policy_gap/gilts.py; src/policy_gap/strategy_lab.py; outputs/strengthening/tables/futures_event_metrics.csv |
| 9 Backtesting/risk | 76–77 | Delivered, reference simulation only | outputs/completion/tables/primary_strategy_metrics.csv; gilt_metrics.csv; gilt_stress.csv |
| 10 Terminal | 78 | Delivered, recorded internal QA | src/policy_gap/dashboard.py; src/policy_gap/dashboard_completion.py; reports/completion/interface_validation.json |
| 11 Final package | 79–80 | Delivered, internal validation; independent review outstanding | reports/completion/acceptance_matrix.md; validation_record.md; research_paper.pdf; research_workbook.xlsx; research_briefing.pptx |

## New remote integrity checks

At the immutable baseline, fetched these 12 UTF-8 files and independently recalculated SHA-256, using an implementation checked against the standard SHA-256 test vector for 'abc'. All 12 matched the recorded expected digests (10 calculation tables and 2 reviewed dashboard source files):

- outputs/completion/tables/data_coverage.csv
- outputs/completion/tables/expanded_scores.csv
- outputs/completion/tables/regime_transitions.csv
- outputs/completion/tables/calendar_three_paths.csv
- outputs/completion/tables/primary_strategy_metrics.csv
- outputs/completion/tables/gilt_metrics.csv
- outputs/completion/tables/gilt_stress.csv
- outputs/completion/tables/macro_current.csv
- outputs/tables/ois_interval_forwards.csv
- outputs/tables/mpc_holdout_metrics.csv
- src/policy_gap/dashboard.py
- src/policy_gap/dashboard_completion.py

Expected digests are in reports/completion/release_validation.json and reports/completion/interface_validation.json. This checks committed artifact integrity, not the correctness of the underlying economic models.

The committed JUnit XML records 51 tests, zero failures/errors/skips. CURRENT_STATE.md separately records 58 passes after the strengthening addendum and exact reproduction of 18 addendum files plus the prior 70 calculation tables. The latter is a recorded result, not a fresh execution in this audit. GitHub Actions had no recorded runs at audit time.

## Sign-off distinction

The existing 30-item acceptance matrix documents the scoped educational release. It does not establish unrestricted institutional execution acceptance. Raw archives and private broker inputs are not committed. Authentic contemporaneous executable quotes, historical financing/borrow/capacity evidence, independent human review and genuinely prospective forecast evaluation cannot be supplied by changing code or relabelling simulations. No positive alpha is claimed. The original mandate prioritises the UK core; international scope and frontier models are optional, not silently outstanding mandatory tasks.

Preserve the frozen holdout and recorded negative findings. On the original machine use `make test`, `make lint`, `make verify-release` and `make verify-strengthening` with the captured caches. Missing raw data on a clean checkout must be reacquired according to source permissions; the hash check must not be bypassed. Do not claim full institutional sign-off until external evidence is obtained and independent review completed.

No model, report, historical source hash, test record or frozen experiment was changed by this reconciliation.
