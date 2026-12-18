# The Policy Gap — current state

## DONE
- Multi-market carry and trend. Run make carry-trend. 16 bond and short-rate futures, 2013 to March 2024, 20% volatility target: 12.2% a year, Sharpe .62, Newey–West p .029, bootstrap p .028–.032, alpha 9.5% a year over always-long (p .039), +24% in 2022, positive with double spreads and without 2014. Failed the deflated Sharpe bar (.71 against .95); 2014 earned 65% of the gain; max drawdown 47%. Data ends March 2024. See reports/strengthening/carry_trend.md.
- Carry and trend on later IBKR prices. Run make carry-trend-ibkr. Primary test, six US and Canadian markets, 1 April 2025 to 16 December 2026: −10.0% of capital, Sharpe −.65, −10.7% with double spreads, Newey–West p .785. The test against the backtest's .62 gives p .061, so inconclusive rather than broken down. Secondary, all 16 markets, April to 16 December 2026: +4.7%, Sharpe .55. The same six markets earned Sharpe .13 over 2013–2024. All 2,478 flagged bars matched second requests; the frozen outputs and the 2013–2024 Sharpe reproduced exactly. Contract files are local and Git-ignored. See reports/strengthening/carry_trend_ibkr.md.
- Kelly-sized rate forecasts. Run make kelly. Design fixed on 2012–2018 (forecast R² .095 vs market forward, half-Kelly 11.9% a year). Test 2019–2026: R² −.090, correlation −.31, Clark–West p .883; only 2019 beat the market forward. £100,000 fell to £54,080 on the 2019–2024 proxy (max drawdown 56.6%), −£11,382 in 2025 and −£2,302 in 2026 on ICE marks. Volatility scaling cut 2022 positions to about five contracts. Neither predictive nor profitable. See reports/strengthening/kelly_rate_forecasts.md.
- Term-structure model challenge. Run make models. Pre-registered Nelson–Siegel Kalman/OU, macro ridge, two-state Markov drift, calibrated trend and their equal-weight combination, all walk-forward. Combination +£1,926.69 on the 2011–2024 OIS proxy (annual Sharpe 0.14, adjusted p .842, deflated Sharpe .036), negative excluding its best month and in tightening. No forecast reached the hurdle in 2025–2026, so cash. Overfitting probability across the five models 0.50. Proxy tracks ICE marks (daily correlation .92). No model passed. All eight outputs/term_models CSVs reproduced exactly. See reports/strengthening/model_challenge.md.
- Deferred SONIA challenge. Run make deferred. Consensus earned £7,297.50 on the 2020–2024 public archive, almost all in the 2022–2023 tightening, then lost £145.50 in broker 2025 and £149.50 in 2026. Worst adjusted p .340 (.681 with the prior-family factor). Only four active easing sessions. All four outputs/deferred CSVs reproduced exactly. See reports/strengthening/deferred_challenge.md.
- Regime extension. Run make regimes. Two new fixed rules and all prior daily comparators failed the robustness requirements. Only nine tightening sessions. All three outputs/regimes CSVs reproduced exactly. 70 pytest passes and Ruff clean. See reports/strengthening/regime_stability.md.
- 16 December 2026 revision. See reports/strengthening/research_addendum.md. Daily SONIA across 214 development and 225 evaluation sessions. Eight fixed rules, 126-session walk-forward committee, long/short/cash controls, roll and cost accounting, paired ten-session blocks and family-wise inference. Development chose cash. Anchor net +£1,229.50 in 2026, −£345.50 in 2025, adjusted p .577. Earlier 188-window OIS proxy −£2,400.31. No rule passed.
- Monthly positive impact flagged in 19/33 cases. Excluding the announcement month, 127/132 long-horizon sets contain zero. Dropping a single meeting can reverse event P&L.
- Forecast development requires pre-2023 publication and origin. 2,013 boundary rows excluded from scoring, eight choices changed. Persistence retained for 28/29 prospective choices, with the three-month CPI ridge alternative. Earlier ledger records retained.
- Frozen restoration via make restore ARCHIVE="/path/to/source-project". Source-free dashboard has snapshot and forward fallbacks, plus daily strategy and meeting sensitivity views in Relative value.
- Original November study. Monthly LP-IV with ONS GVA, UKMPD and matched published instruments. Full-sample impact first-stage t² spans 13.35–19.09 across lag choices and both UKMPD instruments. Longer-run output sets mostly include zero.
- Target-level forecast comparisons and guarded stack sensitivity, with 29 forecasts recorded at actual generation time. The development rule retains persistence for 28 target/horizon pairs.
- Read-only IBKR market inputs cover 2,800 daily bars and four delayed bid/ask snapshots. Sixteen named SONIA futures windows pass signal-time replay. Policy-gap simulated net P&L is −£392.50 at one tick plus £2 fees. Audit detail remains private and local.
- Addendum, chart, protocol and inputs are linked from README.md. `make strengthen` and `make verify-strengthening` use the cached evidence and prior release artifacts.
- Public-data educational release verified 26 November 2026, information cutoff 24 November 2026. Personal research; accurate contribution record in CONTRIBUTIONS.md.
- 545 verified payloads; nine series; 200,586 snapshots; 743 GDP vintage months; 90 macro-complete decisions. Ambiguous vintages quarantined; readonly-query SQLite reconciles with pandas.
- Six macro targets, eleven models, 29 target/horizon choices and 27,137 chronological predictions, with matched scores/HAC and residual bands. Current selections use pre-2023 development only.
- Expanded/timely-GDP/regime/blended policy models, calibration/bootstrap and official-calendar 6,000 paths. V2 later sample is secondary (31 decisions); v1 frozen archived holdout remains unchanged (27).
- Taylor/smoothed/forward rules and 216 calibrated loss cases; four-page official communications dictionary corpus, with limits explicit.
- 304 paired events, 21 sign-restriction representatives, structural LP, primary IV/HAC/AR sets and placebos. Weak primary IV retained as a result.
- DMO/QuantLib independent conventions and coupon-entitlement checks: 1,375 seasoned quotes,99.56% dirty-price match within £.01/£100 and100% accrual agreement. Exceptions retained.
- Thirty-month named-gilt2s5s/2s10s/butterfly/front-end benchmarks, both directions/all costs, lagged sizing/universe, cash/coupon/funding/borrow accounting, capital and full-revaluation risk.
- Ten industrial workspaces, corrected band rendering/sidebar layout and desktop/tablet/mobile checks.22-page paper,5-page guide,two2-page memos,15-slide chart deck/PDF, recalculated workbook, model cards/technical docs, acceptance matrix and internal red-team review.
- Verification on 16 December. 66 tests, Ruff, 563 archive hashes, all nine freeze hashes and 70 CSV hashes passed. All 25 addendum files reproduced exactly, including the private audit. 20,164 rows across 26 workbook tables reconcile and six formulas recalculate. Cache-free export passed 62 tests with four archive checks skipped.
- Evidence: reports/completion/release_validation.json, validation_record.md, interface_validation.json, publication_visual_validation.json and workbook_recalculation.json.

## IN PROGRESS
- Prospective rate forecast log. Run make forecast-record each weekday after 17:00 UTC; make forecast-verify checks the hash chain. First record: signal 16 December 2026, curve 14 December, combination −0.42 bp (half Kelly −5 contracts per £100,000). First judgement after 252 scored forecasts. Rules in research/strengthening/FORECAST_LOG.md.

## NEXT
- Carry and trend needs more unseen data to decide. Score the same frozen code on later IBKR prices as they accumulate, with no rule changes.
- Any new forecasting idea needs fresh data: the 2012–2018 development regime did not carry into 2019–2026, and the test years are now spent. Record the frozen combination forecast prospectively and score it only on later data. Further variants on the same history would raise the deflated Sharpe hurdle.
- Assess the frozen regime protocol on new independent market history. Daily tightening coverage needs at least 11 more active sessions per new rule. Monthly easing coverage also falls short.
- Use the release. New source/model changes require renewed numerical/visual checks. Restore registered inputs first and run make reproduce. Republishing requires renewed visual review.

## BLOCKED / EVIDENCE LIMITS
- Institutional execution acceptance remains unsupported: genuine contemporaneous executable bid/ask/repo/borrow/collateral/capacity data and independent human review are unavailable. Reference-data access alone does not establish fills.
- Mixed skill, imprecise output responses, secondary evaluation, wide GDP bands and negative costed outcomes remain findings. Institutional acceptance requires new evidence about execution and independent validation.
- Complete historical communications, granular credit/fiscal/energy panels and advanced model extensions are not represented as implemented; see acceptance matrix.

## IMPORTANT DECISIONS
- Preserve frozen-v1 code/config/protocol/source-manifest hashes. Completion work is isolated in separate modules/config/manifests/outputs.
- Retrieved archives are not authenticated contemporaneous capture; conservative availability/source-revision grades remain explicit.
- Raw inputs and detailed market audit remain local and Git-ignored. Local branch research/sonia-walk-forward. Dashboard launched on 127.0.0.1:8587 for review.
