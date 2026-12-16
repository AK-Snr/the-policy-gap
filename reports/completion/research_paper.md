# The Policy Gap — Monetary Policy, Expectations and Fixed Income Relative Value

## 1. Abstract and research decision

This study tests whether public macroeconomic information can distinguish conditional normative policy, likely MPC behaviour and SONIA OIS pricing, and whether the resulting differences support a defensible fixed-income relative-value opportunity. The answer from the tested evidence is no trade. Better probabilistic point scores do not establish exceptional forecast skill, and none of the tested costed curve prototypes establishes executable alpha.

The completed analysis uses 9 macro series, 90 macro-complete decisions, source-published historical vintages, sign-restricted event shocks, weak-instrument diagnostics, an independently checked gilt pricer, delayed reference-mark simulations and capital-based risk scenarios. Download counts are provenance measures, not independent sample sizes: effective later-period MPC evaluation contains 31 decisions. This is an original synthesis and implementation of established methods, not a claim of a new economic theorem or independent replication of every cited paper.

The project is owned and directed by the project owner. Contribution details are documented in CONTRIBUTIONS.md. No institution endorses the project. All positions are simulated; no live accounts are connected.

## 2. Question, hypotheses and falsification

The central question is whether differences among appropriate policy under stated assumptions, anticipated central-bank behaviour and market-implied rates predict subsequent relative-value returns after carry, risk and costs. H0 is no incremental predictive content. H1 concerns forecast improvement; H2 regime dependence; H3 distinct surprise factors; H4 market-gap information beyond carry/risk; H5 improved net simulated risk-adjusted performance.

A favourable model is allowed to fail. Economic prescriptions are not forecasts of the committee, OIS rates are not pure physical expectations, and a nonzero gap is not an investment recommendation. Forecast comparisons are chronological and matched by target/date. Negative outcomes, all declared cost cases and ablations remain visible. No parameter was selected to produce desired profits.

The first forecasting experiment was frozen before its 2023-onward score calculation. Version 2 was developed after those scores had been seen. Its later-period evidence is therefore secondary retrospective validation, not a new untouched confirmatory holdout. Candidate selection for current scenarios uses pre-2023 development log loss only. Prior results and the PN2-only preliminary expansion are retained, rather than rewritten as if they had never occurred.

## 3. Data, chronology and source fitness

The primary sources are ONS macro release snapshots and its GDP real-time workbook; BoE Bank Rate, fitted OIS curves, UKMPD and published minutes/calendar; and DMO named-gilt reference files. There are 545 checksummed source payloads and 200,586 macro snapshot rows. The real-time GDP workbook contributes 743 recognised vintage months and 111,290 level/growth entries. Each raw payload has a URL, retrieval timestamp, byte count and SHA256 record.

The observation schema distinguishes series, observation period, units, seasonal adjustment, publication timestamp, conservative availability, vintage, retrieval time, source URL and quality grade. As-of queries select the latest eligible vintage per series/period. An indexed local SQLite store independently reconciles these selections with the Python pipeline. A new database subscription is not required for this sample.

Source-published archives retrieved today are not locally captured contemporaneous records. Date-only releases are delayed conservatively; month-only GDP vintage labels become available at the next month start. Earliest collected targets may differ from original first releases. These are material evidence grades, not hidden qualifications. Current-only price/GDP levels are used for retrospective transmission outcomes, never substituted into historical decision features.

The GDP workbook contains mistyped and conflicting vintage labels. Entire affected columns/months are quarantined; no date is guessed. Historical earnings-title aliases are allowed only with the verified KAI9 identifier, while wrong sector/level candidates were rejected. Quarterly-national-account vintage growth need not match a PN2 first/second-estimate archive with different revision timing. Timely-GDP variants explicitly combine the most recent available observation period from both sources; the old variants remain as ablations.

## 4. Literature and economic framework

Taylor motivates transparent rule sensitivity, while Sims, Hamilton and Jorda explain reaction-function, regime and transmission questions. Nelson–Siegel and Diebold–Li motivate yield-curve factor interpretation; no untested advanced curve model is claimed to outperform the supplied fitted curve. Diebold–Mariano and weak-instrument/HAC literature discipline forecast and causal inference. Jarocinski–Karadi motivates rate/equity separation of information shocks; UKMPD supplies the UK event evidence. Carry, term-premium and backtest-overfitting research cautions against interpreting yield changes or attractive gross returns as alpha.

The bibliography verifies actual publications, authors, dates and DOI metadata. The study adapts selected methods, discusses others and reports its own implementation. It does not claim that metadata verification is independent empirical replication. Mixed-frequency factor models, DSGE/TANK extensions and international spillovers are deliberately not added without demonstrated contribution beyond the UK core.

## 5. Macroeconomic forecasts and uncertainty

The benchmark forecasts are unchanged value, expanding mean and AR(1) with intercept. Training uses only earlier eligible data. GDP/CPI targets in the original archive exercise are earliest collected release estimates; a separate longer GDP database exercise uses official month-resolution vintages. Candidate populations, horizon units and data grades are kept separate.

Uncertainty is estimated prequentially: at each forecast origin, only earlier errors whose targets have already become available may enter the residual window. At most 36 eligible residuals and at least 24 are used. The absolute-error order statistic is ceil((n+1) times coverage), with an infinite band when the finite-sample rank exceeds n. Realised coverage and width are both reported. Exchangeability is not assured in macro time series, so nominal bands are not unconditional guarantees.

Pandemic errors make GDP bands extremely wide. A high hit rate is not necessarily useful uncertainty quantification: the 95% GDP persistence band can remain around 70 percentage points wide while a large shock remains in the residual window. Those wide bands and poor AR(1) results are retained. There is no winsorisation, retrospective smoothing or use of an unobserved target error to narrow a prior forecast. This outcome favours caution over an artificial precision claim.

## 5.1. Six-target, multi-horizon model comparison

The expanded forecasting laboratory produces 27,137 chronological predictions across six targets and eleven fixed candidates. Calendar horizons are current period and 1/3/6/12 months for monthly series, or current quarter and 3/6/12 months for GDP. Persistence, mean, seasonal naive, moving average, AR(1), ARIMA random walk with drift, ridge/Elastic Net autoregressions, ridge/static-factor bridges and a calibrated local-level filter use historical as-of features and only already-published training labels. No advanced-model superiority is presumed.

All candidates are compared on matched origins. MAE, RMSE, bias, directional accuracy, seasonal MASE, rolling interval coverage/width and endpoint quantile loss are retained. Development MAE requires forecasts and outcomes published before 2023. Later tests are exploratory. GDP targets may repeat across origins. HAC tests omit multiplicity adjustment. The static factor bridge is not a full dynamic-factor likelihood; the release-age bridge is not a fitted MIDAS polynomial. Technical documentation specifies every fixed penalty and filter assumption.

Results vary by target and horizon. Some bridge models modestly improve core/services inflation point errors; simple benchmarks remain competitive elsewhere, and every failed challenger is preserved. Wide GDP intervals and sparse independent target periods limit claims of improvement. There is no single model demonstrated to perform exceptionally across the full mandate.

## 6. Probabilistic MPC models and regime checks

Official daily Bank Rate is cross-checked against 72 change-history entries. UKMPD announcement dates supply the historical calendar; four post-April-2026 meetings are added only after their actual BoE minutes/publication dates are verified. Training now reaches 2026-11-05; future scheduled dates have no invented outcomes.

The base ridge multinomial logit uses prior Bank Rate, inflation gap, GDP growth and CPI momentum. Expanded variants add archived core/services inflation, unemployment and regular-pay growth. Timely-GDP variants repair the available-information gap without rewriting v1. A fixed 50:50 empirical-frequency mixture and ex-ante high-inflation/negative-growth rules are explicit challengers. Standardisation and coefficients are estimated on earlier training decisions only; absent classes are regularised rather than assigned zero probability.

The pre-2023-selected current challenger is Expanded / timely GDP. Its secondary later-period Brier is 0.4936 and log loss 0.9210, compared with empirical 0.5888/1.0502. The simpler common-sample base scores 0.4696/0.8680. More features therefore do not reliably dominate the simpler model. Paired five-decision block-bootstrap intervals span no improvement, and regime dummies do not establish stable incremental value. Reliability bins include Wilson intervals to expose sparse outcomes. No exceptional-performance or independently confirmed superiority claim is warranted.

## 7. Three policy paths on comparable conventions

Normative policy follows i* = r* + inflation + 0.5(inflation minus 2) + 0.5(output gap). Neutral real rates 0/1/2% and output gaps -2/0/+2% are explicit scenarios, not observed facts or welfare-optimal estimates. GDP growth is never used as an output gap. The normative range is an assumption range, not a confidence interval.

Descriptive paths use the confirmed official MPC calendar, including the next meeting on 2026-12-17. Sixty five-decision-block parameter resamples with 100 policy draws each produce 6,000 paths. Current macro features and the historical move-size pool remain fixed; no hard zero lower bound is imposed. The bands cover selected policy/parameter variation, not all macro, structural or generated-data uncertainty, and their physical coverage has not been independently calibrated.

Market paths are interval forwards from annual continuously compounded SONIA OIS zero rates. D(t)=exp(-z(t)t), and f(a,b)=[z(b)b-z(a)a]/(b-a). Annual quoted overnight-rate scenarios are mapped with a daily-compounding proxy 365 log(1+r/365). Both sides use the same quarter-year intervals, a source-curve-date 17:00 UTC information approximation and -10/0/+10bp basis sensitivities. Risk premia, liquidity, SONIA/Bank Rate basis and curve estimation remain distinct from physical expectations.

Policy gap is descriptive minus normative; market gap is descriptive minus OIS; normative-market gap is normative minus OIS. The decision screen tests distance beyond conditional path bands under 0/25/50/100bp premium sensitivities. It never converts that rate distance directly into a validated bond-return forecast. The present investment decision is no executable-alpha claim.

## 7.1. Illustrative policy loss and communication evidence

A calibrated backward-looking IS/Phillips recursion compares 12-quarter policy losses under 216 combinations of neutral rate, output/smoothing weights, demand/supply/stress shocks, persistence and transmission lag. The bounded numerical minimiser is compared against unchanged, conventional Taylor and smoothed Taylor paths under identical assumptions. Inflation stabilisation, output stabilisation and rate changes enter an explicit discounted quadratic loss.

This is a transparent conditional scenario exercise. Its initial output gaps, transmission coefficients, shocks and welfare weights are assumed; it is not an estimated causal transmission system, a solved forward-looking New Keynesian model or a uniquely optimal Bank of England recommendation. Sensitivity to these choices is part of the result.

Four verified official 2026 summary pages also form a timestamped communication corpus with transparent inflation/growth/labour/tightening/easing/stability/uncertainty dictionaries. Counts, denominators and review excerpts remain available. This small corpus is not a full historical minutes/speech/voting database; sentiment has not been manually validated, and post-decision pages never predict their own decision.

## 8. Identification, information shocks and weak IV

There are 304 pairwise-complete announcement rate/equity events. The demeaned Target factor and FTSE100 event return are whitened, and 4,096 deterministic rotations are searched. A pure tightening must raise rates and lower equities; a positive information shock raises both. All admissible orientations are retained and 21 representative rotations span the set. Their contributions reconstruct the observed rate surprise exactly. This is an adaptation of established sign restrictions, conditional on two-shock sufficiency and exclusion—not proof that those assumptions hold.

Event contributions are aggregated to fully covered quarters; partial boundary quarters are excluded. Real GDP and CPI are modelled as cumulative log-level changes. Quarterly mean Bank Rate change is instrumented by the pure monetary component, controlling lagged macro changes, lagged rate, information shock and seasonal effects. HAC covariance uses horizon-dependent lags. The primary Bank Rate IV is weak across the reported cases: first-stage robust t-squared values are below the usual F=10 heuristic, which itself is not a validity proof.

Conventional 2SLS intervals are accompanied by Anderson–Rubin acceptance sets over a stated finite grid. Disjoint sets remain disjoint; boundary contact is labelled truncation rather than a falsely bounded interval or a proven infinity. The result is that policy effects are not pinned down precisely under this design. Lead-placebo results are diagnostics, not an exogeneity certificate.

Direct structural local-projection responses per 25bp rate-surprise contribution are reported separately. Their HAC bands condition on the estimated transformation and omit generated-shock uncertainty; rotation envelopes are identification sensitivity ranges, not 95% confidence bands. Information effects, announcement contamination, structural breaks and latest-vintage outcome revisions remain assumptions/limits. The causal analysis is implemented and tested; weak identification is an empirical conclusion, not a missing regression component.

## 9. Named-gilt prices and independent calculation checks

The DMO files supply named-instrument clean/dirty prices, accrued interest, yields and durations for 2015–2017, with 2014 used only for conservative seasoning. Non-conventional/irredeemable and unrecognised schedules are explicitly excluded with counts. Legacy fractional coupon names are parsed. A one-year source-history seasoning rule avoids asserting regular first-coupon terms from an unknown issue date.

QuantLib provides an independent pricing oracle, with UK T+1 settlement, actual/actual semiannual coupons and the DMO's inclusive record-date convention. The distinction matters: a blanket QuantLib seven-day exclusion removes a coupon one business day too soon at the boundary. The wrapper represents the first excluded day, and tests match the DMO's on-record-date cum-dividend rule.

Across 1500 sampled quotes, 1375 support the seasoned regular-schedule statistic: 99.56% of dirty prices agree within one penny per £100, with 100.00% accrual agreement. First-stub and residual source/calculation differences remain in the audit, not silently deleted. These tests validate price/cashflow arithmetic; they do not prove that a historical reference mid was executable.

The DMO explicitly says its reference prices were not prices at which a gilt could or had traded, and notes historical errors. Its direct series stops in July 2017; successor FTSE–Tradeweb reference data are offered for public non-commercial use through its account system. Neither an account nor reference mids alone would certify dealer bid/ask, borrow or actual fills. No account, licence restriction or terms have been bypassed.

## 10. Costed instruments, attribution and risk

The instrument-level study selects conventional issues near 2- and 5-year maturities using lagged source-date membership and DV01, never a future survivor universe. Missing future marks are not replaced with a better-looking survivor. Entry is delayed; source T+1 settlement is used. Neutrality is targeted on the sizing date, and realised entry/exit drift is reported rather than called exactly neutral.

Cash accounting includes dirty-price marks, coupons earned through ex-dividend entitlement, paid coupon cash accumulated to exit, earned-but-unpaid coupon receivables, cash financing, long funding, short borrow and entry/exit spread charges. Assumptions are £1m fixed capital, £100/bp target risk per leg, up to 2x gross leverage, a 10% assumed margin fraction, 50bp annual long funding spread, 50bp borrow and 0.5/1/2/5bp halfspreads. Fixed entry Bank Rate is an assumed cash-financing proxy, not observed repo. No source bid/ask, collateral haircut or stock-loan observation is invented.

There are 30 monthly reference-mark observations. At 1bp halfspread the cumulative excess P&L is long short curve: £-27,119; short long curve: £-13,235. Return and Sharpe definitions use monthly excess P&L divided by fixed committed capital; these are not compounded NAV returns or executable performance. Both curve directions and cash remain in all cost tables. A separate v1 macro-gap prototype on fitted curves is also negative after its stated costs; the named-gilt overlap is too short for its 24-macro-decision training rule, so no fabricated instrument-level macro strategy history is supplied.

Full-revaluation ±100/300bp parallel and non-parallel twists expose risks that inception DV01 does not remove. Borrow, funding, convexity, key-rate, basis, liquidity and margin remain. Scenario shocks have no invented probabilities. The tested evidence supports no trade, rather than selecting the favourable gross direction and hiding costs.

## 10.1. Declared primary strategy benchmarks

The same named-gilt cashflow engine additionally evaluates 2s10s, a 2s5s10s butterfly and front-end duration, both directions at every declared cost level. Quantities and membership remain fixed from lagged source data. Two-leg and butterfly neutral-risk budgets are comparable; the front-end position is deliberately directional and is not presented as a neutral-risk alpha comparison. Actual selected maturities and key-rate exposures are recorded.

These are unconditional reference-price benchmarks, with no fabricated policy-conditioned training history. All net results and transaction-cost break-even levels are retained; an attractive retrospective direction is not a forecast signal. Source mids, assumed borrow/funding and a 30-month sample cannot establish tradable alpha, capacity or liquidity. The original adverse 2s5s results remain alongside the larger declared universe.

## 11. Robustness, prospective accountability and release judgement

The audit preserves the old frozen experiment, preliminary expanded-model scores, source-definition ablations, regime challengers, cost sensitivities, lead tests, rotation sets, interval coverage/width and adverse outcomes. Source and calculation tables are traceable from payloads through scripts to reports. The prospective ledger stores actual generation time, cutoff, next confirmed meeting, probabilities and configuration/source/code hashes. Forecasts are never backdated to their information dates.

A release is complete as an auditable public-data educational study only when its calculation, interface, document and reproducibility checks pass. It is not automatically an institutional trading-system certificate. Exact executable quote/financing evidence, a precise welfare-optimal path, independently identified causal truth and guaranteed exceptional performance cannot be created by adding code. The acceptance matrix records where a limitation is a result, where an optional extension lacks demonstrated value, and where a source/validation gate genuinely remains unavailable.

Before investment use, the study would require properly licensed contemporaneous instrument/quote/cost vintages, capacity/collateral/borrow tests and independent model review. A generated document or a large dataset count does not replace those conditions. No live trading, external publication or automatic monitoring has been configured.

## 12. Reproduction and source trail

Run make setup, make ingest and make extra-data to obtain pinned dependencies and verified caches. Then make research, make holdout, make study, make test and make lint. The original frozen evaluation rejects changed hashes. New sources and analyses are separated under completion manifests, modules, tables and protocols. The dashboard reads computed outputs rather than rendering invented demonstrations.

Primary data: ONS time-series release APIs and GDP real-time workbook; BoE statistics/yield curves, Bank Rate, UKMPD and actual calendar/minutes; DMO historical prices and official gilt formulae. The full payload-level URLs/hashes are in data/metadata/manifest.json and data/metadata/completion/manifest.json. Code is MIT; source data retain their original terms, including underlying market-data rights. Raw datasets remain local and are excluded from Git.

## References and verification scope

John B. Taylor (1993). Discretion versus policy rules in practice. Carnegie-Rochester Conference Series on Public Policy. https://doi.org/10.1016/0167-2231(93)90009-l

Francis X. Diebold, Roberto S. Mariano (1995). Comparing Predictive Accuracy. Journal of Business &amp; Economic Statistics. https://doi.org/10.1080/07350015.1995.10524599

Marek Jarociński, Peter Karadi (2020). Deconstructing Monetary Policy Surprises— The Role of Information Shocks. American Economic Journal: Macroeconomics. https://doi.org/10.1257/mac.20180090

Christopher A. Sims (1980). Macroeconomics and Reality. Econometrica. https://doi.org/10.2307/1912017

James D. Hamilton (1989). A New Approach to the Economic Analysis of Nonstationary Time Series and the Business Cycle. Econometrica. https://doi.org/10.2307/1912559

Òscar Jordà (2005). Estimation and Inference of Impulse Responses by Local Projections. American Economic Review. https://doi.org/10.1257/0002828053828518

Charles R. Nelson, Andrew F. Siegel (1987). Parsimonious Modeling of Yield Curves. The Journal of Business. https://doi.org/10.1086/296409

Francis X. Diebold, Canlin Li (2006). Forecasting the term structure of government bond yields. Journal of Econometrics. https://doi.org/10.1016/j.jeconom.2005.03.005

Douglas Staiger, James H. Stock (1997). Instrumental Variables Regression with Weak Instruments. Econometrica. https://doi.org/10.2307/2171753

T. W. Anderson, Herman Rubin (1949). Estimation of the Parameters of a Single Equation in a Complete System of Stochastic Equations. The Annals of Mathematical Statistics. https://doi.org/10.1214/aoms/1177730090

Whitney K. Newey, Kenneth D. West (1987). A Simple, Positive Semi-Definite, Heteroskedasticity and Autocorrelation Consistent Covariance Matrix. Econometrica. https://doi.org/10.2307/1913610

Domenico Giannone, Lucrezia Reichlin, David Small (2008). Nowcasting: The real-time informational content of macroeconomic data. Journal of Monetary Economics. https://doi.org/10.1016/j.jmoneco.2008.05.010

Ralph S.J. Koijen, Tobias J. Moskowitz, Lasse Heje Pedersen, Evert B. Vrugt (2018). Carry. Journal of Financial Economics. https://doi.org/10.1016/j.jfineco.2017.11.002

Tobias Adrian, Richard K. Crump, Emanuel Moench (2013). Pricing the term structure with linear regressions. Journal of Financial Economics. https://doi.org/10.1016/j.jfineco.2013.04.009

David Bailey, Jonathan Borwein, Marcos López de Prado, Qiji Jim Zhu (2016). The probability of backtest overfitting. The Journal of Computational Finance. https://doi.org/10.21314/jcf.2016.322

Office for National Statistics: time-series releases and real-time GDP database. https://www.ons.gov.uk/economy/grossdomesticproductgdp/datasets/realtimedatabaseforukgdpabmi

Bank of England: yield curves and conventions. https://www.bankofengland.co.uk/statistics/yield-curves

Braun, Miranda-Agrippino and Saha: UK Monetary Policy Event-Study Database. https://www.bankofengland.co.uk/working-paper/2023/measuring-monetary-policy-in-the-uk-ukmpd

Bank of England: confirmed MPC calendar. https://www.bankofengland.co.uk/monetary-policy/upcoming-mpc-dates

UK Debt Management Office: historical prices and limits. https://www.dmo.gov.uk/data/gilt-market/historical-prices-and-yields/

UK Debt Management Office: Formulae for Calculating Gilt Prices from Yields, 4th edition. https://www.dmo.gov.uk/media/334d05fo/yldeqns_v4.pdf

Bibliographic metadata are verified through the DOI registry and official source pages. Method discussion is not independent replication. Full payload URLs/hashes and implementation/protocol records provide the empirical source trail.

## Technical appendix A — Forecast specification

The original unchanged, expanding-mean and AR(1) CPI/GDP archive experiment is immutable. The expanded laboratory covers headline/core/services CPI, regular-pay growth, GDP growth and unemployment. Monthly origins use information eligible at month end; the current origin uses the configured cutoff. Calendar target horizons are 0/1/3/6/12 months for monthly data and 0/3/6/12 for quarterly GDP; horizon zero means an unobserved current-period nowcast. No monthly GDP number is invented. Actual lead from the last observation is also recorded.

Both origin and publication must precede 1 January 2023 for development. Crossing cases are marked boundary_embargo and excluded from scoring. Secondary origins start in 2023. Each training feature vector is materialised from its historical as-of snapshot. Labels are the earliest collected eligible archive estimates, not guaranteed first releases, and must be available by fitting time. Direct-horizon models start after 36 eligible training examples. Feature histories require 24 consecutive observations. Seasonal naive selects the latest observed same-season value; moving average uses three observations. AR(1) is intercept OLS recursively forecast; ARIMA(0,1,0) with drift has forecast last plus horizon times mean difference. No SARIMA search is implied.

Ridge AR uses 12 own lags with fixed penalty .1 on average squared loss. Elastic Net uses .1 total penalty and equal L1/L2 mixing, coordinate descent, at most 100 iterations and 1e-7 convergence tolerance. Bridge regression uses four own lags and the six latest eligible macro values with their age in months. This handles ragged releases by explicitly carrying source values and ages; it is a simple bridge, not a fitted MIDAS lag polynomial. The factor bridge projects the same training-standardised matrix onto its first two singular vectors, then applies ridge. It is a static principal-component bridge, not a full dynamic-factor likelihood. The local-level Kalman filter fixes Q/R=.25 and initial P/R=100; no estimated stochastic-volatility model is claimed. Scaling, principal components and coefficients use training data only. Fixed choices are exploratory, not tuned against 2023+ outcomes.

Current macro candidates are selected separately by target/horizon using pre-2023 MAE only. All candidates remain in later-period comparisons. Report MAE, RMSE, forecast-minus-actual bias, direction accuracy and seasonal MASE using the origin's known seasonal-difference scale. Paired absolute-loss comparisons use Bartlett HAC with lag at least the calendar horizon and report a normal approximation only with n>=30. These are exploratory, unadjusted multiple comparisons. Multiple monthly origins may forecast the same quarterly GDP target; unique target counts prevent treating each origin as an independent quarter. Selection is not independent replication.

Prediction bands use at most 36 earlier realised errors whose targets were available at the origin; at least 24 are required. For nominal coverage c, q is sorted absolute error at rank ceil((n+1)c), and the band is forecast +/- q. If the rank exceeds n the band is infinite. Early forecasts without enough eligible errors have no calibrated band and must not be interpreted as interval forecasts. Coverage, width and mean endpoint quantile loss are reported by target/model/horizon. Exchangeability is not assured. Pandemic GDP bands demonstrate why coverage without sharpness can be uninformative. CRPS is not reported for an unspecified full predictive distribution.

## Technical appendix B — Committee probabilities and path construction

Ridge multinomial likelihood models cut/hold/hike. Training-only centring/scaling, explicit absent-class regularisation and fixed shrinkage preserve valid probabilities. Original inputs are prior Bank Rate, inflation gap, GDP growth and CPI momentum. Expanded inputs add services/core, wages and unemployment. Timely-GDP variants use the latest known observation period across PN2 and the real-time workbook. Regimes are known-date rules, not smoothed latent states. The code/config define the exact penalty and class priors. Empirical frequencies, 90% hold and 50:50 mixtures remain benchmarks. Brier=sum over classes of (p-onehot)^2; log loss=-log(p of realised class). Reliability uses five bins and Wilson intervals. Paired uncertainty resamples five-decision circular blocks; its finite-sample limitations remain.

The selected current challenger minimises pre-2023 log loss only. Sixty five-decision-block parameter fits each produce 100 policy draws at confirmed official meeting dates. Macro features and the historical move-size pool stay fixed. Integrating the resulting step functions over identical quarter-year intervals yields descriptive averages; these are converted using a daily-compounding continuous proxy. OIS interval forward f(a,b)=(z(b)b-z(a)a)/(b-a) and discount D(t)=exp(-z(t)t). Source-date 17:00 UTC is an approximation, not a documented intraday executable quote. Basis and premium sensitivities are assumptions. Path bands are not calibrated complete physical coverage.

## Technical appendix C — Normative loss exercise

The Taylor sensitivity rule is i*=r*+pi+.5(pi-2)+.5*x. Neither r* nor x is observed. An additional calibrated reduced-form scenario model uses x_next=.7*x-.2*(lagged_i-pi-r*)+demand_shock and pi_next=2+.7*(pi-2)+.15*x+supply_shock. Shocks decay geometrically. It is backward-looking, not a solved forward-looking New Keynesian equilibrium or identified causal model.

For 12 quarters, minimise sum .99^k*((pi_next-2)^2+lambda*x_next^2+gamma*(i-i_previous)^2) with 0<=i<=15. L-BFGS-B solves the bounded smooth objective. All scenarios retain unchanged, conventional Taylor and smoothed-Taylor comparators under identical assumptions. The grid varies neutral real rate 0/1/2, three output/smoothing weight pairs, lag 0/1/2 quarters, persistence .5/.85 and base/supply/downturn/financial-stress shocks. These calibrated financial-stress shocks are not measured stress indices. Finite-horizon policy, terminal effects and bound dependence limit interpretation. A conditional numerical minimum is not a uniquely appropriate statutory recommendation.

## Technical appendix D — Identification and inference

The paired UKMPD Target/FTSE event vector is demeaned and whitened. A deterministic 4,096-angle grid retains rotations with monetary (rate positive, equity negative) and information (both positive) loadings, with 21 representatives spanning the admissible set. Contributions sum back to the observed target surprise. Two-shock sufficiency, signs, exclusion and uncontaminated windows are maintained assumptions.

Fully covered quarterly shocks instrument quarterly mean Bank Rate changes in cumulative log GDP/CPI local projections, with lagged macro/rate and contemporaneous information controls. HAC lag is horizon+1. First-stage robust t squared diagnoses relevance; F=10 is a heuristic. Just-identified 2SLS is instrument-outcome covariance divided by instrument-policy covariance after controls. Anderson-Rubin tests invert the robust instrument coefficient in outcome-beta*policy; the -20..20 grid step .05 retains disjoint sets and flags boundary truncation. Weak results remain. Direct structural surprise LP/HAC and rotation ranges are separate conditional sensitivities; ordinary bands condition on estimated shocks and omit generated-instrument uncertainty. Lead tests cannot establish exclusion.

## Technical appendix E — Instrument valuation and returns

QuantLib independently checks DMO yield/accrual/dirty-price calculations, T+1, actual/actual semiannual coupons and the inclusive DMO record date. One-year source seasoning avoids unverified first stubs; excluded names and residual mismatches remain audited. Per-100-pound quantities are q_i=direction*risk_weight_i*100GBP_per_bp/source_DV01_i, proportionally scaled to at most 2x lagged gross capital. The original 2s5s uses weights (1,-1); 2s10s (1,-1), butterfly (.5,-1,.5), front-end (1,0). Tenors are nearest available conventional issues, with actual maturities reported. Quantities/membership use lagged source data; missing future marks fail instead of survivor replacement.

P&L=q*(exit_dirty-entry_dirty)+earned_paid_coupons+earned_receivables+cash_interest-funding-borrow-spreads. Initial cash=-q*entry_dirty; paid coupons accumulate to exit. Ex-dividend sales may retain receivables; purchases already ex-dividend do not earn the next coupon. Funding/borrow are assumed 50bp, cash uses fixed entry Bank Rate, and halfspreads .5/1/2/5bp multiply entry+exit absolute DV01. Returns are monthly excess P&L/fixed £1m capital. Sharpe uses sqrt(12)*mean/stdev, not compounded NAV. Benchmark 2-leg risk is £100/bp each; butterfly total long and short DV01 are each £100/bp. Front-end duration is directional and is not a duration-neutral comparator. Both directions are reported. Break-even spread holds every other assumption fixed and can be negative. No rank by retrospective profitability is a trading signal.

Numerical DV01=[P(y-1bp)-P(y+1bp)]/2; convexity is the central second difference. Full revaluation under parallel/twist shocks is compared with first/second-order approximations in the risk outputs. A neutral sizing-date parallel DV01 does not remove entry drift, curvature, basis, borrow, liquidity or collateral risk. Source mids/fitted curves and assumed costs cannot certify executable returns or capacity.