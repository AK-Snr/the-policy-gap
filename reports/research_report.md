# The Policy Gap
Monetary policy, expectations and fixed-income relative value

## Research decision
Development evidence does not establish investable excess returns or statistically superior policy forecasting. Final acceptance remains withheld. Personal research owned and directed by the project owner; contribution record: CONTRIBUTIONS.md. No independent validation is claimed.

## Scope and source coverage
Cutoff: 2026-11-24T00:00:00Z. The study uses 63,483 archived ONS observations, 421 UKMPD announcement/press-conference records and fitted BoE SONIA OIS curves. Latest eligible curve date: 2026-11-20. The manifest records source URLs, UTC retrieval times and SHA256 hashes. Bank Rate daily observations are cross-checked against the official change history. Source rights are unchanged by this project's code licence.

## Macro forecasting
Expanding unchanged-value, mean and AR(1) models use information from eligible ONS archived snapshots. Pre-2023 development samples contain 86 CPI and 29 GDP target periods per model. Targets are earliest collected archive estimates, not guaranteed original first releases. GDP is quarter-on-quarter seasonally adjusted growth; CPI is year-on-year inflation. The pandemic and failed forecasts remain in the sample. AR(1) does not beat simple comparators consistently. Current macro forecasts remain point forecasts without calibrated intervals.

## Probabilistic MPC forecasts
The source event calendar is joined to official daily Bank Rate. Macro-complete decisions: 86. Conditional ridge multinomial logit uses prior rate, inflation gap, GDP growth and inflation momentum. Features come from conservative archived as-of queries. Means/scales are estimated from training rows only; each scored decision follows all training decisions. The current model's source-event coverage ends at the date recorded in mpc_decisions.csv; a current projection is conditional, not a calendar-specific promise.

There are 35 development test decisions. Macro-logit Brier is 0.3166, compared with empirical-frequency 0.4959. Log loss is 0.8674, compared with 0.8359. Lower is better. These metrics disagree about superiority. Circular five-event block-bootstrap intervals for score differences span zero. Small samples, sparse cut/hike classes, regime shifts and source revisions preclude an exceptional-performance claim. Reliability bins are diagnostic; no fitted calibration correction has occurred. A separate frozen archived-forecast holdout is reported below.

## Frozen archived forecasting holdout
Across 27 MPC decisions from 2023 onward, macro-logit Brier is 0.4820 versus empirical 0.6178; log loss is 0.8901 versus 1.1059. Lower is better. Point estimates favour the macro model, but paired block-bootstrap intervals span zero. Unchanged-value inflation/growth forecasts remain competitive with AR(1). This is retrospective source-archive evaluation, not a contemporaneously registered live forecast record. Input/code/protocol hashes were frozen before score calculation. No model parameter was changed in response.

## Comparable policy paths
Path A is a conditional Taylor-rule sensitivity surface, using explicit neutral-rate and output-gap assumptions; it is not an optimal welfare solution. Path B simulates 4,000 policy scenarios with eight evenly spaced opportunities per year and fixed macro features. Move magnitudes are drawn only from already observed decisions. Path C is the fitted OIS interval forward, not a pure physical expectation of Bank Rate. Model and normative annual quoted rates are mapped to continuous rates using a 365-day compounding proxy. SONIA basis sensitivities are -10/0/+10bp.

Path comparisons use the same quarter-year intervals and source-curve-date information cutoff (17:00 UTC daily-close approximation). This avoids pairing later macro information with older market pricing. Descriptive bands reflect policy draws conditional on fitted parameters and fixed macro; they omit parameter and macro uncertainty. Normative minima/maxima are assumption ranges, not confidence intervals. Gap definitions follow the mandate; none alone is a trading recommendation.

## Transmission research
Joint target/path/QE conditional local projections are implemented with lagged macro controls and horizon-dependent HAC covariance. Source event factors are aggregated to monthly CPI and quarterly GDP frequency; dependent variables are future changes in those macro rates. These are conditional associations. Information shocks, shared underlying price inputs, full-sample factor construction and latest-vintage outcomes prevent an identified causal interpretation. Causal acceptance is withheld rather than inferred from significant coefficients.

## Costed relative-value development study
The strategy trades hypothetical 2-year/5-year zero-coupon cashflows priced on genuine fitted OIS curves. These are not observed executable gilt or swap returns. Both legs have £100/bp entry risk with zero net parallel DV01. A 25bp signal threshold is fixed in the registered development protocol. Signals use only archived macro information available at the source curve date; publication and execution are delayed. No later macro release enters a historical signal.

At a 1bp halfspread per leg on entry and exit, the macro-gap strategy has currency P&L -7,039.90 over 55 monthly development observations, with 16 active months. Funding charges assume 50bp annually on gross entry value. Halfspread sensitivities of 0.5/1/2/5bp, an unconditional same-risk curve strategy and cash are retained on the same dates. Exact cash accounting separates carry/roll, curve movement, cash financing, funding and spreads. Entry DV01 neutrality is tested; key-rate, convexity and exit exposure remain. No capital denominator is specified, so percentage returns and Sharpe ratios are not reported.

This study uses latest-vintage fitted market curves and hypothetical instruments. It cannot establish real-time executable alpha. Its cost and financing assumptions require instrument-level validation before an investment conclusion.

## Validation and remaining acceptance gates
Numerical, chronology, source-integrity, probability, accounting and UI tests are documented in VALIDATION_REPORT.md. Contributions are recorded separately in CONTRIBUTIONS.md. The 2023+ archived macro/MPC forecasting holdout has been evaluated under a frozen protocol; the executable-market investment holdout remains withheld. Remaining gates include authenticated first-release/market vintages, broader macro inputs, calibrated macro uncertainty, identified causal transmission, executable instruments/costs, comprehensive portfolio risk, independent review and final publication QA. A generated report is not a claim that the full master mandate is complete.

## Reproduction
Run make setup and make ingest once, then make research, make test and make lint. make dashboard launches the local workstation. EXTENSION_PROTOCOL.md records fixed modelling assumptions; PROTOCOL_AMENDMENTS.md records convention corrections. forecast_ledger.jsonl stores timestamped conditional forecasts and protocol/config hashes. No live trading or scheduled monitoring is configured.
