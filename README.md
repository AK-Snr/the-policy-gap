# The Policy Gap | UK monetary policy & fixed income

Personal research into the gap between illustrative policy prescriptions, Monetary Policy Committee behaviour and market-implied interest rates. The central investment question is whether evidence of that gap supports a defensible, cost-adjusted trading decision.

**Research verdict: no trade supported by the tested evidence.** This is a public-source educational research study, not an executed investment strategy or a claim of institutional execution readiness.

## Start here

| Deliverable | Purpose |
|---|---|
| [Research paper](reports/completion/research_paper.pdf) · [text](reports/completion/research_paper.md) | Research question, methods, findings and limitations |
| [Executive memorandum](reports/completion/executive_memorandum.pdf) | Decision-oriented summary |
| [Research briefing](reports/completion/research_briefing.pdf) | Presentation of results |
| [Research workbook](reports/completion/research_workbook.xlsx) | Supporting calculations |
| [November evidence addendum](reports/strengthening/research_addendum.md) | Identification, forecast and instrument-level extensions |
| [Validation record](reports/completion/validation_record.md) · [red-team review](reports/completion/red_team_review.md) | Documented historical checks and methodological challenges |
| [Independent archived-output reconciliation](reports/portfolio_reconciliation.md) | Fresh arithmetic and frozen-file checks; no model retraining |
| [Data manifest](DATA_MANIFEST.md) · [contribution record](CONTRIBUTIONS.md) | Provenance, access restrictions and accurate ownership/assistance disclosure |

## Main findings

- The expanded forecast challenger does not consistently outperform the simpler baseline.
- The monthly identification extension improves instrument relevance but does not establish precise long-run output effects or validate exclusion.
- Negative costed strategy results remain in the evidence record. Reference prices and assumed transaction costs are not executable quotes or realised investment returns.

These findings are reported research results; a fresh independent reproduction has not been performed as part of this documentation change. Raw and processed data are deliberately excluded from Git. Source rights and access conditions must be respected when reproducing the study.

## Research overview

The expanded study contains **545 checksummed public-source payloads, nine macro series and 90 macro-complete MPC decisions**. It distinguishes illustrative appropriate policy, conditional committee behaviour and SONIA OIS pricing. Its investment conclusion is **no trade supported by the tested evidence**.

The local research workstation provides ten documented analytical workspaces with source-linked calculations. Start it locally using the reproduction instructions below; the loopback address is not a public demonstration.

The [November evidence addendum](reports/strengthening/research_addendum.md) adds monthly identification with published comparison instruments, target-weighted forecast validation, and a delayed-entry simulation on named ICE SONIA futures. It includes the measured first-stage gains, remaining output uncertainty and the costed results.

## Methods and evidence

- Six macro targets, eleven fixed benchmark/challenger models, current-period and calendar-horizon forecasts, training-only features/scaling, seasonal MASE, paired HAC comparisons and prequential bands. Later v2 comparisons remain secondary.
- Archived core/services inflation, unemployment and earnings; 743 recognised GDP vintage months with ambiguous columns quarantined. An indexed readonly-query SQLite database reconciles with Python as-of selection.
- Committee probabilities, empirical/blend/regime/timely-GDP ablations, reliability/Wilson intervals and paired bootstrap. Current selections use pre-2023 development loss only.
- Confirmed MPC dates, 6,000 policy/parameter paths, matched OIS intervals and basis/premium sensitivities.
- Taylor/smoothed/forward alternatives and 216 calibrated policy-loss cases. These are assumption-conditional scenarios, not estimated welfare-optimal policy.
- Four timestamped official communication pages with dictionary counts/review excerpts, not a validated historical sentiment model.
- Sign-restricted monetary/information shocks, 21 rotations, structural local projections, Bank Rate IV, HAC, Anderson–Rubin sets and placebos. The original quarterly first stage is weak. The monthly addendum improves relevance and measures the remaining uncertainty around output effects.
- Independent DMO/QuantLib gilt checks: 99.56% of 1,375 sampled seasoned dirty prices within £0.01/£100; accrual agreement 100%. Stub/source discrepancies remain audited.
- Thirty-month named-instrument reference-price benchmarks: 2s5s, 2s10s, butterfly and front-end duration, both directions/all costs, coupon rights, lagged sizing, funding/borrow, fixed-capital returns and full-revaluation risk.

The development-selected expanded policy challenger has secondary Brier 0.4936/log loss 0.9210 over 31 common decisions, versus simpler base 0.4696/0.8680 and empirical 0.5888/1.0502. More inputs do not consistently improve later performance. Every tested named-gilt direction is negative at the stated 1bp halfspread and other assumed costs. All candidates/adverse results remain.

## Deliverables

The current package is under `reports/completion/`: research paper and learning guide (PDF/Markdown); executive and policy memoranda (PDF/Markdown); 15-slide chart presentation (PPTX/PDF); formula workbook; technical documentation; model cards; 30-item acceptance matrix; internal red-team review and machine-readable validation evidence.

Expanded calculations are in `outputs/completion/tables/`; scope/results in `study_summary.json`. Source hashes are in `data/metadata/manifest.json` and `data/metadata/completion/manifest.json`. Raw/processed data remain local and Git-ignored. `research/completion/forecast_ledger.jsonl` records actual generation times and source/config/code fingerprints.

Original v1 outputs, reports and frozen hashes remain. Its 27-decision archived 2023+ forecast holdout is unchanged. The 31-decision new matched comparison is a different sample, not a rewritten or fresh confirmatory holdout.

The addendum uses `outputs/strengthening/tables/` and `data/metadata/strengthening/manifest.json`. `make strengthen` reruns its analyses and report using the prior study artifacts and the captured inputs in `data/raw/strengthening/`. `make verify-strengthening` repeats the calculations in a temporary directory and compares every result file by hash. The broker input capture and instrument-level audit are local Git-ignored data.

## Reproduce

Tested on macOS arm64/Python 3.14.7 with pinned dependencies:

```sh
make setup          # once: environment and dependencies
make ingest         # original source cache
make extra-data     # additional primary sources
make research       # original development study
make holdout        # frozen archived forecasting evaluation
make study          # expanded calculations/database
make publish        # reports/deck/workbook/documentation
make verify-release # tests/lint, hashes, repeated tables, reconciliations
make dashboard      # localhost:8501; Ctrl-C stops the server
```

`make reproduce` runs the calculation/publication/release sequence. Missing raw sources require network access; cached computation is offline. Publication needs LibreOffice (`POLICY_GAP_SOFFICE`, PATH or bundled desktop runtime); release checks use `pdfinfo`. Browser/publication review records describe actual observations. Changed data/code require renewed review.

## Evidence limits

Software/research release is distinct from unrestricted institutional execution approval. Retrieved archives are not locally captured contemporaneous records; earliest collected targets need not be first releases. Month-labelled GDP vintages use conservative availability. OIS/DMO sources are fitted/revised reference data, with assumed spread/financing/borrow, not executable quotes or fills. Limited samples, weak IV, fixed future macro assumptions and multiple comparisons prevent exceptional-skill or precise causal claims.

The acceptance matrix identifies scoped/unsupported elements: complete historical communications, granular credit/fiscal/energy panels, estimated term premia, executable quote/borrow/collateral/capacity evidence and independent human validation. More database capacity cannot supply those facts. No live account, external publication or monitoring is configured.

MIT applies to code only. Source publications retain their original rights; availability is not a blanket redistribution licence.
