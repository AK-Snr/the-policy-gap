# Executive research memorandum

## 1. Abstract and research decision

This study tests whether public macroeconomic information can distinguish conditional normative policy, likely MPC behaviour and SONIA OIS pricing, and whether the resulting differences support a defensible fixed-income relative-value opportunity. The answer from the tested evidence is no trade. Better probabilistic point scores do not establish exceptional forecast skill, and none of the tested costed curve prototypes establishes executable alpha.

The completed analysis uses 9 macro series, 90 macro-complete decisions, source-published historical vintages, sign-restricted event shocks, weak-instrument diagnostics, an independently checked gilt pricer, delayed reference-mark simulations and capital-based risk scenarios. Download counts are provenance measures, not independent sample sizes: effective later-period MPC evaluation contains 31 decisions. This is an original synthesis and implementation of established methods, not a claim of a new economic theorem or independent replication of every cited paper.

The project is owned and directed by the project owner. Contribution details are documented in CONTRIBUTIONS.md. No institution endorses the project. All positions are simulated; no live accounts are connected.

## 6. Probabilistic MPC models and regime checks

Official daily Bank Rate is cross-checked against 72 change-history entries. UKMPD announcement dates supply the historical calendar; four post-April-2026 meetings are added only after their actual BoE minutes/publication dates are verified. Training now reaches 2026-11-05; future scheduled dates have no invented outcomes.

The base ridge multinomial logit uses prior Bank Rate, inflation gap, GDP growth and CPI momentum. Expanded variants add archived core/services inflation, unemployment and regular-pay growth. Timely-GDP variants repair the available-information gap without rewriting v1. A fixed 50:50 empirical-frequency mixture and ex-ante high-inflation/negative-growth rules are explicit challengers. Standardisation and coefficients are estimated on earlier training decisions only; absent classes are regularised rather than assigned zero probability.

The pre-2023-selected current challenger is Expanded / timely GDP. Its secondary later-period Brier is 0.4936 and log loss 0.9210, compared with empirical 0.5888/1.0502. The simpler common-sample base scores 0.4696/0.8680. More features therefore do not reliably dominate the simpler model. Paired five-decision block-bootstrap intervals span no improvement, and regime dummies do not establish stable incremental value. Reliability bins include Wilson intervals to expose sparse outcomes. No exceptional-performance or independently confirmed superiority claim is warranted.

## 10. Costed instruments, attribution and risk

The instrument-level study selects conventional issues near 2- and 5-year maturities using lagged source-date membership and DV01, never a future survivor universe. Missing future marks are not replaced with a better-looking survivor. Entry is delayed; source T+1 settlement is used. Neutrality is targeted on the sizing date, and realised entry/exit drift is reported rather than called exactly neutral.

Cash accounting includes dirty-price marks, coupons earned through ex-dividend entitlement, paid coupon cash accumulated to exit, earned-but-unpaid coupon receivables, cash financing, long funding, short borrow and entry/exit spread charges. Assumptions are £1m fixed capital, £100/bp target risk per leg, up to 2x gross leverage, a 10% assumed margin fraction, 50bp annual long funding spread, 50bp borrow and 0.5/1/2/5bp halfspreads. Fixed entry Bank Rate is an assumed cash-financing proxy, not observed repo. No source bid/ask, collateral haircut or stock-loan observation is invented.

There are 30 monthly reference-mark observations. At 1bp halfspread the cumulative excess P&L is long short curve: £-27,119; short long curve: £-13,235. Return and Sharpe definitions use monthly excess P&L divided by fixed committed capital; these are not compounded NAV returns or executable performance. Both curve directions and cash remain in all cost tables. A separate v1 macro-gap prototype on fitted curves is also negative after its stated costs; the named-gilt overlap is too short for its 24-macro-decision training rule, so no fabricated instrument-level macro strategy history is supplied.

Full-revaluation ±100/300bp parallel and non-parallel twists expose risks that inception DV01 does not remove. Borrow, funding, convexity, key-rate, basis, liquidity and margin remain. Scenario shocks have no invented probabilities. The tested evidence supports no trade, rather than selecting the favourable gross direction and hiding costs.

## 11. Robustness, prospective accountability and release judgement

The audit preserves the old frozen experiment, preliminary expanded-model scores, source-definition ablations, regime challengers, cost sensitivities, lead tests, rotation sets, interval coverage/width and adverse outcomes. Source and calculation tables are traceable from payloads through scripts to reports. The prospective ledger stores actual generation time, cutoff, next confirmed meeting, probabilities and configuration/source/code hashes. Forecasts are never backdated to their information dates.

A release is complete as an auditable public-data educational study only when its calculation, interface, document and reproducibility checks pass. It is not automatically an institutional trading-system certificate. Exact executable quote/financing evidence, a precise welfare-optimal path, independently identified causal truth and guaranteed exceptional performance cannot be created by adding code. The acceptance matrix records where a limitation is a result, where an optional extension lacks demonstrated value, and where a source/validation gate genuinely remains unavailable.

Before investment use, the study would require properly licensed contemporaneous instrument/quote/cost vintages, capacity/collateral/borrow tests and independent model review. A generated document or a large dataset count does not replace those conditions. No live trading, external publication or automatic monitoring has been configured.

## Thesis invalidation and alternatives

The no-trade conclusion would be challenged by genuinely prospective, matched-risk policy-gap returns that exceed cash/carry benchmarks after observed executable spread, borrow, financing and collateral costs, with stable out-of-sample forecast gains. A positive reference-mark direction alone does not meet that test. Plausible alternatives include compensation for duration/curve risk, carry, risk premia, stale data and sample selection. Until that evidence exists, simulated research and continued prospective accountability are the defensible uses.