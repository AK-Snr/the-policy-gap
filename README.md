# THE POLICY GAP

Personal educational UK monetary-policy and fixed-income research. **Development release; the full mandate is incomplete and final acceptance is withheld.** AI-generated engineering and analysis are disclosed. No live trading or simulated investment performance is presented.

## What runs

- Checksummed ONS CPI D7G7 and quarterly GDP IHYQ releases and published archive versions.
- Conservative as-of vintage selection with source/retrieval/publication metadata.
- Expanding unchanged, mean and AR(1) forecasts; pre-2023 development evaluation using archived snapshots and earliest archived targets.
- Conditional Taylor-rule parameter sensitivity, explicitly assumed neutral rates/output gaps.
- BoE fitted SONIA OIS curve history and continuously compounded interval forwards.
- UKMPD event ingestion and descriptive factor/yield correlations.
- Regular coupon-date bond pricing, DV01, convexity, neutral sizing and basic cash P&L functions.
- Read-only ten-view Streamlit terminal; generated development PDF, workbook, memos and briefing deck.

No probabilistic MPC model, matched three-path gap, causal transmission estimate, costed RV strategy, final holdout result or complete portfolio is available. Tabs for incomplete analyses say so explicitly. The software does not offer a final-holdout evaluation command.

## Reproduce

Tested on macOS arm64 with Python 3.14.7. Run from this repository:

```sh
make setup       # create venv, install exact tested package versions and project
make ingest      # download missing source files; serial requests, stop at HTTP 429
make research    # offline cached computation and publications
make test        # numerical, chronology, cache, output and dashboard checks
make lint
make dashboard   # http://127.0.0.1:8501 ; Ctrl-C stops the server
```

`make reproduce` runs tests and cached research. The original download requires internet access and current public-source availability. Requests do not bypass access restrictions. Cached payloads are immutable: use a new vintage path to refresh a changed source. Hashes detect local tampering; they do not certify the source's economic accuracy.

`configs/research.json` sets the as-of cutoff and development boundary. **Changing the holdout boundary creates a new experiment.** The initial 2023+ holdout remains unevaluated. Merely excluding later observations in latest-vintage data does not create real-time history; those separate diagnostics are labelled accordingly.

## Files

- `research/CHARTER.md`, `HYPOTHESES.md`, `RISK_REGISTER.md`, `LITERATURE_MAP.md`: scope, falsification, assumptions and preliminary sources.
- `data/metadata/manifest.json`: source URLs, retrieval times and SHA256 hashes. Source payloads under `data/raw/` and `data/vintages/` are local/private and Git-ignored.
- `data/metadata/observations.parquet`: ONS archival observations and provenance. `ois.parquet`: latest-vintage fitted market curves, not tradable quotes.
- `outputs/tables/`: numeric results; `outputs/summary.json`: explicit completion status.
- `reports/research_report.pdf`, `research_report.md`, `research_workbook.xlsx`, `research_briefing.pptx`, `executive_memo.md`, `monetary_policy_memo.md`: development publications.
- `VALIDATION_REPORT.md`, `KNOWN_LIMITATIONS.md`, `PROJECT_STATUS.md`, `CURRENT_STATE.md`: actual verification and remaining work.

## Interpretation

Source ONS archives are historical release snapshots retrieved today, not locally captured contemporaneous vintages. Midnight publication metadata is delayed until the following UTC day. This conservative convention prevents same-day intraday claims. The earliest archived target may not be the original first release. Source archive coverage and historical corrections require further review before confirmatory inference.

BoE OIS spot rates are continuously compounded annual percentages; software converts them to decimals before discounting. Curve observations are conservatively available two calendar days after date and are used only for latest-vintage market diagnostics. They retain risk-premium, liquidity, basis, estimation and revision limitations. The present market as-of policy is not sufficient for a genuine real-time backtest.

Normative scenario ranges are not confidence intervals or optimum policy. GDP growth is not an output gap. Event factor correlations do not establish causal effects and factor construction may use the same underlying prices.

MIT applies to project code only. ONS, BoE and underlying vendor data retain source terms. No source-data redistribution or institutional affiliation is implied. Contributions: user supplied mandate and permitted-use confirmation; AI produced this implementation and development analysis; independent human validation pending.
