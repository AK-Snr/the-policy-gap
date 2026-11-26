# The Policy Gap — current state

## DONE
- Original personal research mandate retained in research/MASTER_MANDATE.md. Accurate contribution record consolidated in CONTRIBUTIONS.md.
- V1 foundation, industrial Streamlit workstation, 27 original passing tests, frozen 2023+ archived forecast experiment; original data/config/code hashes must remain unchanged.
- V2 completion study now runs: `.venv/bin/python -m policy_gap.completion_run research`.
- Separate V2 config/protocol: configs/completion.json, research/completion/PROTOCOL.md. Sources ingested by completion_data.py; 545 total verified payloads (186 original + 359 additional), zero outstanding downloads.
- Added services/core CPI, unemployment, earnings, price/GDP levels, ONS real-time GDP workbook, DMO 2014-seasoning/2015–17 named-gilt reference prices, official MPC calendar and actual June/July/September/November 2026 minutes.
- 200,586 snapshot rows, 743 GDP vintage months; 90 macro-complete decisions including 4 verified additions. New-model later-period comparisons are SECONDARY, not fresh confirmatory holdouts.
- Source-fitness audit found sparse PN2 publication coverage vs quarterly-national-account vintages. Added timely-GDP variants; preliminary PN2-only v2 scores retained in research/completion/PN2_only_preliminary_scores.csv. Current challenger selected using PRE-2023 development only, not later scores.
- Ex-ante regimes, rolling residual prediction bands, reliability/bootstrap comparisons, official-calendar 6,000-path projections with parameter variation.
- Rate/equity sign restrictions across 21 representative admissible rotations and 304 paired events; structural LP plus Bank Rate IV, HAC, first-stage diagnostics, Anderson–Rubin sets and lead placebos. Primary IV weak across all cases: publish as negative identification result, not a precise causal claim.
- DMO/QuantLib: 99.56% of sampled seasoned regular dirty prices within £0.01/£100; accrual 100%. DMO record date is inclusive; QL wrapper uses 6-business-day exclusion to represent the 7-business-day record convention. First-stub/irredeemable/name exceptions and source errors remain audited.
- Named-gilt 30-month costed reference-mark benchmarks, coupon entitlement/receivables, lagged universe/DV01 sizing, financing/funding/borrow, capital/limits and full-revaluation stresses. Both directions negative under tested costs.
- Local readonly-query SQLite database: data/processed/completion/research.sqlite; as-of SQL reconciles with pandas.
- Existing v2 outputs: outputs/completion/study_summary.json and tables/. Intermediate raw/processed data are private and Git-ignored.
- 10 initial new tests pass; additional calendar/database/portfolio/source tests added and need full final run.

## IN PROGRESS
- Complete publication/dashboard/release integration and full final validation. Do not stop at the computed-analysis milestone.

## NEXT
1. Finish completion_publish.py: source-backed full paper, comprehensive study guide, model cards, memos, deck, formula workbook. Use bundled soffice for independent recalculation/rendered QA (load_workspace_dependencies has supplied runtime paths).
2. Integrate completion tables in the existing industrial dashboard (new sample/source/IV/gilt/risk controls); retain v1 evidence and distinguish v2 secondary samples. Dashboard/reporting are not frozen v1 code.
3. Run all tests/lint, numeric reproducibility and independent workbook recalculation. Verify screenshots/publication layouts, update acceptance matrix, model validation/red-team and state docs, then Git checkpoint.
4. Evaluate any remaining genuine human-only data-access blocker; no fake execution certification or forced profitable result.

## IMPORTANT DECISIONS
- DO NOT EDIT frozen files: configs/research.json; original protocols; data/metadata/manifest.json; behaviour.py, analytics.py, data.py, pipeline.py, holdout.py. `research/holdout_freeze.json` enforces hashes. New work is separate completion_* modules/config/manifest.
- V2 artifacts are exploratory after v1 holdout was seen. More features did not consistently beat the simple base later; preserve all candidates, ablations and adverse results.
- GDP workbook ambiguous/mistyped vintage columns/months are fully quarantined; never guess dates. Month-level availability is conservatively next month start. ONS publication-family differences are not forced to agree.
- Only reference mid-prices and fitted OIS curves are available; DMO says mids are not executable prices. Tradeweb successor data need an account and remain reference prices. No live accounts/trading or licence bypass.
- Research completion does not require alpha or precise causal effects. Weak instruments/no trade are valid results. Full mandate acceptance must not conceal unavailable execution evidence.
- Core project: /Users/kayrasener/Documents/ChatGPT/Policy project/the-policy-gap. Dashboard localhost:8501. CUA not used yet this turn; prior screenshot is v1.
