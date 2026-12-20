# The Policy Gap — current state

## DONE
- 20 December 2026. On codex/sterling-forecast. See reports/strengthening/sterling.md and sterling.html. Reproduce pinned runs with make sterling mpc sterling-view. Protocols and model code committed before scoring. One week ahead 58/64 scheduled MPC decisions correct (18/21 changes), OIS 57/64 with better Brier loss. 91-day Bank Rate 84.1% direction vs OIS 85.4%. 21-session SONIA skill −11.95%. Risk beats EWMA in point estimates only. Diversified simulation £161,643 from £100,000, 6.21% annualised, drawdown 11.21%, 93.8% of profits from equities and gold. Bond-only £108,776 vs cash £120,003. No portfolio passed. Raw inputs including public sources under data/raw/sterling/2026-12-20/ stay ignored.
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
- Verification 20 December. 136 tests and Ruff passed. Sterling and MPC scores reproduced, 25 earlier files verified, Mac agent startup and installed paper-daily passed. HTML exercised at 320/390/1220px. See release evidence below for prior workbook and archive checks.
- Evidence: reports/completion/release_validation.json, validation_record.md, interface_validation.json, publication_visual_validation.json and workbook_recalculation.json.

## IN PROGRESS
- User approved weekday paper monitoring at 18:30 UTC on this Mac. Agent uk.thepolicygap.paper-monitor runs make paper-daily in ~/Library/Application Support/The Policy Gap/paper/ while logged in. The installed runtime owns live records and the latest reports/strengthening/sterling.html. Project files are the launch snapshot. Logs under ~/Library/Logs/The Policy Gap/. See reports/strengthening/sterling.md for status and removal. At launch two original frozen rate records, one sterling and one MPC, no mature outcomes. No automatic orders.
- Initial forecast on 20 December from 17 December curve, 72.4% rise on 4 February 2027 (early monitoring only), 4.21% mean on 18 March. Review continuous targets at 252 scored origins. Keep ledgers separate and never backfill.

## NEXT
- Check scheduled capture health and live outcomes in the installed directory. Do not retune on scored history. Refresh the official MPC calendar before 2028.
- Carry and trend needs more unseen data to decide. Score the same frozen code on later IBKR prices as they accumulate, with no rule changes.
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
