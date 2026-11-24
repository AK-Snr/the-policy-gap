# THE POLICY GAP — Development research report

As-of: 2026-11-24T00:00:00Z. Personal educational research. AI-generated implementation and analysis; no independent human validation. Incomplete Tier 1 research, not an investment recommendation.

## Question and research status
Can real-time macro information identify differences between conditional normative policy, expected MPC behaviour and OIS pricing that predict fixed-income relative value? The present release establishes a data foundation and development benchmarks. No alpha, causality or statistically confirmed hypothesis is reported. Final holdout remains unexamined by evaluation code.

## Source coverage
63483 rows across ONS release snapshots; 740 observations eligible at the chosen date. Latest usable BoE OIS curve: 2026-11-20. UKMPD contains 421 eligible announcement/press-conference records; these are separate events, not all MPC meetings. Source payloads and hashes are in data/metadata/manifest.json.

## Forecast evidence
Pre-2023 archival development evaluation predicts the next observation from the most recent eligible source snapshot. Scores use the earliest archived target estimate available in our collection. These are not necessarily the original first releases. CPI is year-on-year percent; GDP is quarter-on-quarter seasonally adjusted percent. Forecasts are one observation ahead, not arbitrary maturity-aligned policy paths. The sample includes the pandemic and is not winsorised. AR(1) and expanding-mean forecasts are compared with unchanged-value forecasts. No statistical superiority is inferred from point error metrics. Sparse quarterly vintages, archive incompleteness and calendar alignment remain limitations. Missing source values are omitted, not imputed.

## Three-path architecture
Path A is a conditional Taylor sensitivity grid using the latest CPI, assumed neutral real rates and assumed output gaps. Its range is a scenario range, not a statistical confidence interval. It is not an optimal monetary policy calculation. Path B is not yet estimated: no independently validated MPC decision history has been ingested. Path C is fitted SONIA OIS interval forwards computed from continuously compounded annual spot rates. These contain risk premia, SONIA/Bank Rate basis and liquidity effects. No normative, descriptive or market gaps are published until all three paths share horizons and rate conventions. A nonzero gap alone does not support a trade.

## Event-study evidence
UKMPD source factors and yield surprises are joined by GMT announcement timestamp and isMPC flag. Reported correlations are descriptive. Factors share underlying market prices; full-sample construction and information shocks prevent a causal or real-time signal interpretation. LIBOR/SONIA transitions, outliers and event-window identification need further review. No new high-frequency identification is claimed.

## Investment and risk
There is no backtested portfolio or investment return claim. Regular coupon-date bond pricing, finite-difference DV01, convexity, DV01-neutral sizing and basic cash P&L accounting are software-tested. The pricer excludes gilt ex-dividend calendars, accrued interest and stubs. Tradable instrument histories, financing, bid/ask spreads, carry/roll and timestamp-aligned signals remain required before a defensible curve strategy can be evaluated. Fitted zero curves alone do not establish executable P&L.

## Falsification and release decision
H0–H5 remain untested. Final acceptance is WITHHELD. The source manifest, conservative as-of controls and tests support engineering reproducibility, not institutional validation. The literature map is preliminary. Probabilistic MPC estimation/calibration, causal transmission, economic regimes, uncertainty intervals, matched policy paths, costed RV tests, portfolio validation and external review remain incomplete.

## Reproduction
Run make test, make research, and make dashboard after make setup and make ingest. make research is cached/offline. make ingest downloads any missing source payloads and verifies cached hashes. No scheduled monitoring is configured. See README.md for the precise environment and commands.
