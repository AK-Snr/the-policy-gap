# The Policy Gap — current state

## DONE
- Personal research; owner directs scope. Contributions consolidated in CONTRIBUTIONS.md; original mandate retained in research/MASTER_MANDATE.md.
- 186 source payloads, zero download failures; 63,483 ONS snapshot rows. Official Bank Rate cross-check: 72 matching changes.
- Macro benchmarks, archived as-of infrastructure and 345 pre-2023 development forecast rows.
- Ridge MPC probabilities: 86 macro-complete source decisions, 35 development test decisions; reliability and block-bootstrap diagnostics.
- Common-horizon, common-convention conditional three-path scenarios and basis sensitivities; source-date information alignment.
- Conditional local projections with HAC intervals; no causal claim.
- 55-month hypothetical curve simulation, neutral entry DV01, delayed execution, cost/funding/carry reconciliation; negative net results retained.
- Frozen 2023+ archived forecasting holdout: 27 MPC decisions and 183 macro forecast rows. Model point scores improve; bootstrap intervals span zero. Market-investment holdout withheld.
- 2000s industrial terminal, all ten workspaces execution-tested; browser basis selection and holdout sample switching verified.
- Regenerated PDF/XLSX/PPTX/memos, ledger, source/experiment records. 27 tests and Ruff pass.

## IN PROGRESS
- Full master-mandate acceptance remains withheld; this is a functioning research prototype with explicit empirical limits.

## NEXT
- Broader macro inputs and calibrated macro forecast uncertainty.
- Authenticate first-release completeness and contemporaneous executable market inputs/costs.
- Credible causal identification and regime/parameter robustness.
- Complete instrument-level portfolio/scenario engine and independent review.
- Expanded literature/mastery materials and exhaustive publication/accessibility QA.

## BLOCKED
- Primary executable-market holdout lacks contemporaneous executable quote/instrument/cost vintages in current public fitted-curve data. No fabricated replacement is permissible.
- Causal interpretation lacks sufficiently validated identification; conditional associations are published instead.

## IMPORTANT DECISIONS
- No tuning to manufacture exceptional performance. Negative results and benchmark comparisons remain visible.
- Archived forecast holdout code/config/source-manifest/protocol hashes are frozen. Do not change those files and overwrite this experiment; register amendments/new experiments explicitly.
- Reproduce: make research; make holdout; make test; make lint. Source ingestion needed only for missing files. Dashboard: make dashboard, localhost:8501.
- Overview/projection data cutoff 24 Nov 2026; OIS comparison source date 20 Nov 2026. UKMPD model event coverage ends 30 Apr 2026.
- Canonical forecast holdout status is outputs/holdout_summary.json; outputs/summary.json retains primary market holdout NOT_EVALUATED.
