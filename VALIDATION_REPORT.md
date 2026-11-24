# Validation report — 24 November 2026

Full acceptance withheld. This is internal validation, not independent peer review. See CONTRIBUTIONS.md.

## Engineering checks

27 pytest checks pass. Ruff passes. Cached development research and frozen archived forecasting holdout execute successfully. Repeated runs reproduced all 26 CSV outputs byte-for-byte; frozen hashes remained unchanged. Numerical checks cover discount/forward identities, closed-form bonds, DV01/convexity, neutral sizing, probabilities (including absent classes), training-only standardisation, seeded paths, matched-interval rate conversion, cash/carry/financing identities, cost monotonicity and conditional HAC estimation.

Data checks cover source hashes, duplicate/schema rejection, conservative publication availability, post-release revision rejection, historical as-of selection, unseen targets and strict training/feature chronology. Official daily Bank Rate agrees with 72 independently parsed BoE rate-change entries. The 186-payload manifest has no outstanding download failures. Original source first-release completeness and contemporaneous market-vintage authenticity have not been independently established.

## Forecast evidence

Development: 86 CPI / 29 GDP targets per model, and 35 MPC test decisions. CPI AR(1) MAE ≈0.29245 vs unchanged ≈0.29070 percentage points. GDP AR(1) performs worse than simpler comparators through the pandemic; failed outcomes are retained.

Frozen archived holdout (2023 onward): 46 CPI / 15 GDP targets per model and 27 MPC decisions. MPC Brier: macro 0.48198 vs empirical 0.61779; log loss: macro 0.89012 vs empirical 1.10586. Paired circular-block confidence intervals span zero. CPI MAE: AR(1) 0.36708 vs unchanged 0.35870. GDP MAE: AR(1) 0.32094 vs unchanged 0.28667. No exceptional-performance or statistical-superiority claim is warranted.

The retrospective forecasting protocol and code/config/source-manifest hashes were frozen before calculating holdout scores. Reproduction rejects changed frozen hashes. The market-investment primary holdout is a distinct, withheld evaluation; source fitted curves do not supply authentic executable quote vintages/costs.

## Investment and transmission

55-month latest-vintage curve development simulation, 16 active macro-signal months. Entry parallel DV01 neutrality is within numerical tolerance. Row-by-row P&L reconciles as carry/roll + curve movement + cash financing − funding − spread cost. At 1bp halfspread, macro-gap P&L is approximately −£7,039.90; this is hypothetical cashflow currency P&L, not observed executable returns. All spread sensitivities and cash/unconditional benchmarks remain visible. No Sharpe is supplied without a capital denominator.

Conditional local projections and horizon-specific HAC intervals run. Causal identification remains withheld; the software does not equate correlations/associations with policy effects.

## Interface and publications

All ten workspaces run against actual outputs. Automated sample selection loads the 27-event holdout table. Browser checks verified the industrial layout, a basis change from 0 to +10bp with changed gaps, and archived-holdout switching with the expected numeric scores. Screenshot: outputs/figures/industrial-workstation.jpg. No prominent repetitive contribution banners remain; the accurate record is available in Audit trail.

Workbook model, path, RV and holdout sheets reconcile to CSVs at 1e-12 tolerance. The illustrative formula and its cached price of 100 are tested. A live spreadsheet calculation engine has not recalculated the workbook. The PDF first page has been visually inspected; the briefing deck is generated, but exhaustive publication visual QA and assistive-technology/device coverage remain open.
