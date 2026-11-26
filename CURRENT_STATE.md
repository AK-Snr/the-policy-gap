# The Policy Gap — current state

## DONE
- Evidence addendum dated 26 November 2026. Monthly LP-IV with ONS GVA, UKMPD and matched published instruments. Full-sample impact first-stage t² spans 13.35–19.09 across lag choices and both UKMPD instruments. Longer-run output sets mostly include zero.
- Target-level forecast comparisons and guarded stack sensitivity, with 29 forecasts recorded at actual generation time. The development rule retains persistence for 28 target/horizon pairs.
- Read-only IBKR market inputs cover 2,800 daily bars and four delayed bid/ask snapshots. Sixteen named SONIA futures windows pass signal-time replay. Policy-gap simulated net P&L is −£392.50 at one tick plus £2 fees. Audit detail remains private and local.
- Addendum, chart, protocol and inputs are linked from README.md. `make strengthen` and `make verify-strengthening` use the cached evidence and prior release artifacts.
- Final addendum checks: 58 tests passed and Ruff passed. All 18 addendum result files and all 70 prior calculation tables reproduced exactly. The original holdout freeze matched its recorded hashes.
- Public-data educational release verified 26 November 2026, information cutoff 24 November 2026. Personal research; accurate contribution record in CONTRIBUTIONS.md.
- 545 verified payloads; nine series; 200,586 snapshots; 743 GDP vintage months; 90 macro-complete decisions. Ambiguous vintages quarantined; readonly-query SQLite reconciles with pandas.
- Six macro targets, eleven models, 29 target/horizon choices and 27,137 chronological predictions, with matched scores/HAC and residual bands. Current selections use pre-2023 development only.
- Expanded/timely-GDP/regime/blended policy models, calibration/bootstrap and official-calendar 6,000 paths. V2 later sample is secondary (31 decisions); v1 frozen archived holdout remains unchanged (27).
- Taylor/smoothed/forward rules and 216 calibrated loss cases; four-page official communications dictionary corpus, with limits explicit.
- 304 paired events, 21 sign-restriction representatives, structural LP, primary IV/HAC/AR sets and placebos. Weak primary IV retained as a result.
- DMO/QuantLib independent conventions and coupon-entitlement checks: 1,375 seasoned quotes,99.56% dirty-price match within £.01/£100 and100% accrual agreement. Exceptions retained.
- Thirty-month named-gilt2s5s/2s10s/butterfly/front-end benchmarks, both directions/all costs, lagged sizing/universe, cash/coupon/funding/borrow accounting, capital and full-revaluation risk.
- Ten industrial workspaces, corrected band rendering/sidebar layout and desktop/tablet/mobile checks.22-page paper,5-page guide,two2-page memos,15-slide chart deck/PDF, recalculated workbook, model cards/technical docs, acceptance matrix and internal red-team review.
- Final checks:51 pytest passes; Ruff;545 source hashes; unchanged frozen-v1 hashes;70 original/expanded CSV tables reproduced byte-for-byte;26 workbook tables/20,252 rows reconciled; six formulas independently recalculated by LibreOffice. Actual-time ledger and source/artifact review hashes retained.
- Evidence: reports/completion/release_validation.json, validation_record.md, interface_validation.json, publication_visual_validation.json and workbook_recalculation.json.

## IN PROGRESS
- None for this verified public-data release.

## NEXT
- Use the release. New source/model changes require renewed numerical/visual checks. Commands: make study, make publish, make verify-release; source-clean checkouts also need ingestion.

## BLOCKED / EVIDENCE LIMITS
- Institutional execution acceptance remains unsupported: genuine contemporaneous executable bid/ask/repo/borrow/collateral/capacity data and independent human review are unavailable. Reference-data access alone does not establish fills.
- Mixed skill, imprecise output responses, secondary evaluation, wide GDP bands and negative costed outcomes remain findings. Institutional acceptance requires new evidence about execution and independent validation.
- Complete historical communications, granular credit/fiscal/energy panels and advanced model extensions are not represented as implemented; see acceptance matrix.

## IMPORTANT DECISIONS
- Preserve frozen-v1 code/config/protocol/source-manifest hashes. Completion work is isolated in separate modules/config/manifests/outputs.
- Retrieved archives are not authenticated contemporaneous capture; conservative availability/source-revision grades remain explicit.
- Raw/processed data stay local and Git-ignored. Local Git checkpoint includes code, source metadata, outputs and reports; no remote, external publication or live trading.
- Dashboard localhost:8501; project /Users/kayrasener/Documents/ChatGPT/Policy project/the-policy-gap.
