# The Policy Gap — current state

## DONE
- 23 December 2026, research/decision-forecast. See reports/strengthening/decisions.md. Eight-bank cut/hold/rise forecast locked on 2004–2012, tested once on 787 unseen decisions 2013–2026. One week: 82.3% right vs 74.1% always hold, 94 of 204 moves called (needed half), beats the bill-based benchmark (p .002). After the test: no gain over Australian swaps, US or UK prices. Better price data is the way to more accuracy. The test is spent. make decision-forecast.
- User approved a weekday recording job at 18:30 UTC on this Mac. Agent uk.thepolicygap.decision-forecast works in ~/Library/Application Support/The Policy Gap/decisions/ while logged in, and that copy owns the live decision ledger. Do not record from the project folder. make decision-job-status, decision-job-sync (copy its log here), decision-job (reinstall after code or calendar changes), decision-job-remove. Eight practice entries so far, none that count. No orders, nothing published.
- 23 December 2026, research/world-trend. See reports/strengthening/world_trend.md. 15 repairs compared on 10 used countries, all three signals with separate sizing locked, tested once on 13 unseen countries, 1990–2026. Sharpe .45, accuracy 54.2% vs 55.2% for always lower, deflated Sharpe .86, so failed. Negative since April 2024. No single country matters now. These countries are spent. Do not tune further to reach .95. make world-trend.
- 23 December 2026, research/economic-trend. See reports/strengthening/economic_trend.md. Price trend, carry and OECD first-release economic trend on 11 untested rate futures, 2013–March 2024. Sharpe .68, accuracy 53.6% (p .026) vs market pricing, deflated Sharpe .77, so failed. Without the Italian short bond accuracy is 51.5% (p .18). Third signal and variable bet size added nothing significant. These markets are now spent. make economic-trend.
- Lower-turnover SONIA candidate +£2,219.50 on previously studied ICE marks, −£285 in 2025. Recovered 30 daily settlements, +£235.50, tied long. No validated edge. See reports/strengthening/sonia_cost.md.
- 20 December 2026, codex/sterling-forecast. See reports/strengthening/sonia_only.md. Rates only, revised vs prior net −£1,224 vs −£2,697 on 2025–4 Nov 2026 ICE marks. Settlement −£90 and spread −£519 separately. No forecast beat market pricing. Reproduce with make sonia-test sonia-accrual sonia-spread. Stop historical selection.
- See reports/strengthening/sterling.md and sterling.html. Run make sterling mpc sterling-view. MPC one week ahead 58/64 vs OIS 57/64 with better Brier loss. Diversified simulation £161,643 from £100,000, 93.8% of profits from equities and gold. Bonds £108,776 vs cash £120,003. No portfolio passed.
- Earlier December results under reports/strengthening/. Multi-market carry and trend earned 12.2% a year (Sharpe .62) on 16 futures in 2013–March 2024, failed deflated Sharpe and lost 10% in the later six-market primary IBKR test (inconclusive, p .061). Short full-universe period +4.7%. make carry-trend and make carry-trend-ibkr.
- Kelly forecasts failed in 2019–26, R² −.090, correlation −.31. Term models, deferred and daily regime tests all failed robustness. See kelly_rate_forecasts.md, model_challenge.md, deferred_challenge.md and regime_stability.md in reports/strengthening/. Reproduce with make kelly models deferred regimes.
- 16 December 2026 revision. See reports/strengthening/research_addendum.md. Daily SONIA across 214 development and 225 evaluation sessions. Eight fixed rules, 126-session walk-forward committee, long/short/cash controls, roll and cost accounting, paired ten-session blocks and family-wise inference. Development chose cash. Anchor net +£1,229.50 in 2026, −£345.50 in 2025, adjusted p .577. Earlier 188-window OIS proxy −£2,400.31. No rule passed.
- Monthly positive impact flagged in 19/33 cases. Excluding the announcement month, 127/132 long-horizon sets contain zero. Dropping a single meeting can reverse event P&L.
- Forecast development requires pre-2023 publication and origin. 2,013 boundary rows excluded from scoring, eight choices changed. Persistence retained for 28/29 prospective choices, with the three-month CPI ridge alternative. Earlier ledger records retained.
- Frozen restoration via make restore ARCHIVE="/path/to/source-project". Source-free dashboard has snapshot and forward fallbacks, plus daily strategy and meeting sensitivity views in Relative value.
- Original November study. Monthly LP-IV with ONS GVA, UKMPD and matched published instruments. Full-sample impact first-stage t² spans 13.35–19.09 across lag choices and both UKMPD instruments. Longer-run output sets mostly include zero.
- Target-level forecast comparisons and guarded stack sensitivity, with 29 forecasts recorded at actual generation time. The development rule retains persistence for 28 target/horizon pairs.
- Read-only IBKR data. Sixteen named SONIA windows, −£392.50 at one tick plus £2 fees. Audit remains private.
- make verify-strengthening checks the cached addendum against prior evidence.
- Public-data educational release verified 26 November 2026, information cutoff 24 November 2026. Personal research; accurate contribution record in CONTRIBUTIONS.md.
- 545 verified payloads; nine series; 200,586 snapshots; 743 GDP vintage months; 90 macro-complete decisions. Ambiguous vintages quarantined; readonly-query SQLite reconciles with pandas.
- Six macro targets, eleven models, 29 target/horizon choices and 27,137 chronological predictions, with matched scores/HAC and residual bands. Current selections use pre-2023 development only.
- Expanded/timely-GDP/regime/blended policy models, calibration/bootstrap and official-calendar 6,000 paths. V2 later sample is secondary (31 decisions); v1 frozen archived holdout remains unchanged (27).
- Taylor/smoothed/forward rules and 216 calibrated loss cases; four-page official communications dictionary corpus, with limits explicit.
- 304 paired events, 21 sign-restriction representatives, structural LP, primary IV/HAC/AR sets and placebos. Weak primary IV retained as a result.
- DMO/QuantLib independent conventions and coupon-entitlement checks: 1,375 seasoned quotes,99.56% dirty-price match within £.01/£100 and100% accrual agreement. Exceptions retained.
- Thirty-month named-gilt2s5s/2s10s/butterfly/front-end benchmarks, both directions/all costs, lagged sizing/universe, cash/coupon/funding/borrow accounting, capital and full-revaluation risk.
- Ten industrial workspaces, corrected band rendering/sidebar layout and desktop/tablet/mobile checks.22-page paper,5-page guide,two2-page memos,15-slide chart deck/PDF, recalculated workbook, model cards/technical docs, acceptance matrix and internal red-team review.
- Verification 20 December. 155 tests and Ruff passed. SONIA, sterling and MPC scores reproduced, 25 earlier files verified, Mac agent startup and installed paper-daily passed. HTML exercised at 320/390/1220px. See release evidence below for prior workbook and archive checks.
- Evidence: reports/completion/release_validation.json, validation_record.md, interface_validation.json, publication_visual_validation.json and workbook_recalculation.json.

## IN PROGRESS
- User approved weekday paper monitoring at 18:30 UTC on this Mac. Agent uk.thepolicygap.paper-monitor runs make paper-daily in ~/Library/Application Support/The Policy Gap/paper/ while logged in. The installed runtime owns live records and the latest reports/strengthening/sterling.html. Project files are the launch snapshot. Logs under ~/Library/Logs/The Policy Gap/. See reports/strengthening/sterling.md for status and removal. One new SONIA-only record, no mature outcomes. Run make sonia-verify there. No orders.
- Initial forecast on 20 December from 17 December curve, 72.4% rise on 4 February 2027 (early monitoring only), 4.21% mean on 18 March. Review continuous targets at 252 scored origins. Keep ledgers separate and never backfill.

## NEXT
- Check reports/strengthening/sonia_monitor.md in the installed directory when BoE curves resume on 4 Jan 2027. Check provider continuity. Refresh MPC calendar before 2028.
- March 2027 marks recovered from ICE clearing arrays. Complete 2022 and 2024 windows after the ICE rate limit resets. Continue the observed-settlement forward test.
- The 2012–18 development regime did not carry into 2019–26. Judge the frozen combination prospectively.
- Assess the frozen regime protocol on new independent market history. Daily tightening coverage needs at least 11 more active sessions per new rule. Monthly easing coverage also falls short.
- Use the release. New source/model changes require renewed numerical/visual checks. Restore registered inputs first and run make reproduce. Republishing requires renewed visual review.

## BLOCKED / EVIDENCE LIMITS
- Institutional execution acceptance remains unsupported: genuine contemporaneous executable bid/ask/repo/borrow/collateral/capacity data and independent human review are unavailable. Reference-data access alone does not establish fills.
- Mixed skill, imprecise output responses, wide GDP bands and negative costed outcomes remain findings.
- Complete historical communications, granular credit/fiscal/energy panels and advanced model extensions are not represented as implemented; see acceptance matrix.

## IMPORTANT DECISIONS
- Preserve frozen-v1 code/config/protocol/source-manifest hashes. Completion work is isolated in separate modules/config/manifests/outputs.
- Retrieved archives are not authenticated contemporaneous capture; conservative availability/source-revision grades remain explicit.
- Raw inputs and detailed market audit remain local and Git-ignored. Base branch research/sonia-walk-forward.
