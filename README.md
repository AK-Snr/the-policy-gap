# The Policy Gap

Personal UK monetary-policy and fixed-income research. The project owner directs the research; contribution details are recorded once in [CONTRIBUTIONS.md](CONTRIBUTIONS.md). **Full master-mandate acceptance remains withheld.**

## Implemented

- 186 checksummed public-source payloads: current/archived ONS CPI and GDP, BoE OIS curves, UKMPD, daily Bank Rate and official change history.
- Conservative historical as-of selection; 63,483 snapshot observations. Daily Bank Rate agrees with 72 official rate-change entries.
- Unchanged, expanding-mean and AR(1) macro forecasts; chronological development and frozen 2023-onward archived forecasting holdout.
- Ridge multinomial MPC probabilities with training-only standardisation, empirical/hold benchmarks, reliability bins and paired block-bootstrap uncertainty.
- Normative rule sensitivity, conditional stochastic policy paths and OIS interval forwards on common horizons/rate conventions/information dates; basis sensitivities and explicit gap definitions.
- Conditional local projections with HAC intervals. These are associations; causal identification is withheld.
- Costed 2y/5y DV01-neutral hypothetical-cashflow simulations on genuine fitted curves, with delayed execution, carry/roll, financing, funding, spread sensitivities and cash/unconditional benchmarks.
- Regular coupon-date bond pricing, DV01, convexity, sizing and accounting.
- A compact 2000s industrial workstation: slate-blue title bar, light-grey panels, square controls, Tahoma/Arial, restrained charts. Ten functional workspaces.
- Generated PDF, workbook, briefing deck, memos, model cards, validation record and timestamped forecast ledger.

## Results

The archived MPC holdout has 27 decisions: macro-logit Brier 0.4820 versus empirical 0.6178; log loss 0.8901 versus 1.1059. Both point metrics improve, but paired uncertainty intervals span zero. This is encouraging, not proof of exceptional performance. Simple unchanged-value inflation/growth forecasts remain competitive with AR(1).

The registered curve simulation loses about £7,040 at a 1bp halfspread across 55 development months (16 active months), with £100/bp risk on each leg and a 50bp annual gross-notional funding charge. All cost sensitivities and failed results remain visible. These are hypothetical currency P&L amounts on fitted source curves, not observed executable bond returns or proven alpha. No capital denominator or Sharpe claim is supplied.

## Reproduce

Tested on macOS arm64 / Python 3.14.7, using the pinned environment:

```sh
make setup       # create environment and install exact tested packages
make ingest      # cache sources; serial archive requests, stop on HTTP 429
make research    # cached offline development analytics and publications
make holdout     # reproduce frozen archived macro/MPC forecast evaluation
make test
make lint
make dashboard   # http://127.0.0.1:8501 ; Ctrl-C stops the server
```

The existing holdout files and freeze are versioned. `make holdout` rejects changes to its frozen code/config/protocol/source-manifest hashes. A changed experiment must be registered separately; do not overwrite unfavourable results. `make reproduce` runs tests and development research; use `make holdout` explicitly to reproduce the archived holdout. On a source-clean checkout, run ingestion first; network/source availability is required only for missing raw files. Cached files are immutable and are not silently refreshed.

## Research boundaries

Source-published ONS archives are historical snapshots retrieved today, not locally captured contemporaneous data. Earliest archived estimates may differ from first releases. Date-only releases are conservatively delayed; intraday macro availability is not claimed. Fitted OIS curves are latest-vintage, revisable and lack executable bid/ask histories. The forecast holdout is retrospective archived-source evaluation; the primary executable-market investment holdout remains withheld.

Path comparisons use a 17:00 UTC source-date information approximation. Annual quoted overnight rates use a daily-compounding continuous proxy; this is not a full SONIA calendar replication. Descriptive paths hold macro features fixed and assume eight evenly spaced opportunities per year. Their simulation bands omit parameter and macro uncertainty. Normative gaps and neutral rates are assumed scenarios, not an estimated welfare optimum. See `research/EXTENSION_PROTOCOL.md` and `PROTOCOL_AMENDMENTS.md`.

Remaining full-mandate gates: broader macro inputs, authenticated first-release and market-vintage review, calibrated macro uncertainty, credible causal transmission identification, actual executable instruments/costs, comprehensive portfolio scenarios/attribution, independent review and final publication QA. No live trading or scheduled monitoring is configured.

## Deliverables

- `reports/research_report.pdf`, `.md`: methods, development/holdout evidence and limitations.
- `reports/research_workbook.xlsx`: reconciled calculation tables and a formula-based worked example.
- `reports/research_briefing.pptx`, `executive_memo.md`, `monetary_policy_memo.md`.
- `outputs/tables/`: all numeric evidence; `outputs/holdout_summary.json`: archived holdout status; `outputs/summary.json`: development/market status.
- `data/metadata/manifest.json`: source URL, hash, size and UTC retrieval timestamp; raw data remain private/local and Git-ignored.
- `research/holdout_freeze.json`, `HOLDOUT_PROTOCOL.md`, `forecast_ledger.jsonl`: experiment and forecast records.
- `CURRENT_STATE.md`, `PROJECT_STATUS.md`, `VALIDATION_REPORT.md`, `KNOWN_LIMITATIONS.md`.

MIT applies to code only. Source publications and ONS/BoE/underlying-vendor data retain their original rights. No data redistribution or institutional affiliation is implied.
