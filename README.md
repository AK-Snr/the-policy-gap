# The Policy Gap

Personal UK monetary-policy and fixed-income research. The project owner directs the work; the accurate contribution record is maintained once in [CONTRIBUTIONS.md](CONTRIBUTIONS.md).

The expanded study contains **545 checksummed public-source payloads, nine macro series and 90 macro-complete MPC decisions**. It distinguishes illustrative appropriate policy, conditional committee behaviour and SONIA OIS pricing. Its investment conclusion is **no trade supported by the tested evidence**.

The [local research workstation](http://127.0.0.1:8501/) has ten workspaces with navy title bars, grey panels, square controls and source-linked calculations.

## Decisions at eight central banks · 23 December 2026

One model now [forecasts cut, hold or rise](reports/strengthening/decisions.md) at eight
central banks. On 787 decisions at seven unseen banks from 2013 to 2026 it was right
82.3% of the time a week ahead, against 74.1% for always saying hold. It called 46% of
the actual moves in advance, below the locked target of half. It beat a benchmark made
from free short rates, but adds nothing where swap prices are available, so it is not
evidence of a trading edge. `make decision-record` logs forecasts of coming decisions.

## Repaired model on unseen countries · 23 December 2026

The three-signal model was [repaired on used countries, locked and tested once](reports/strengthening/world_trend.md)
on 13 countries the project had never used. Over 1990–2026 it earned 2.7% a year
after assumed costs (Sharpe 0.45) and called direction 54.2% of the time, less than
the 55.2% from always predicting lower rates than priced. Its deflated Sharpe ratio
was .86 against a required .95, so it failed. It has lost money since April 2024.

## Three-signal rates test · 23 December 2026

A [locked test](reports/strengthening/economic_trend.md) of price trend, carry and
economic trend on 11 untested rate markets earned 7.2% a year after costs in
2013–March 2024 (Sharpe 0.68) and called rates correctly 53.6% of the time against
market pricing. It failed the deflated Sharpe test, .77 against a required .95. Half
the profit came in 2022, and the accuracy result depends on the Italian short bond.

## SONIA-only results · 20 December 2026

The [lower-turnover experiment](reports/strengthening/sonia_cost.md) earned
£2,219.50 after modeled costs across previously studied ICE marks. It lost money
in 2025 and matched a long position in the newly recovered November–December
settlement window. The candidate is in forward testing.

The [revised forecast](reports/strengthening/sonia_only.md) reduced the two-period
loss from £2,697 to £1,224 after costs on recorded ICE futures marks. It still
trailed market pricing. Settlement and spread tests also lost money. No equity,
gold or interest income is included. The [paper monitor](reports/strengthening/sonia_monitor.md)
started flat and records new forecasts on weekdays.

## Sterling forecasts and paper results · 20 December 2026

[Open the interactive report](reports/strengthening/sterling.html) or read the
[results and limitations](reports/strengthening/sterling.md). The one-week model
called 58 of 64 scheduled MPC decisions correctly, one more than an OIS proxy
that had slightly better probability scores. In the separate 2019–26 simulation,
£100,000 grew to £108,776 in sterling bonds and £161,643 in a diversified
portfolio, versus £120,003 in cash. Global equities and gold supplied most of the
gain. Neither portfolio met the predeclared standard for a trading advantage.

Run `make sterling mpc sterling-view` to reproduce the studies with the local
pinned files. For fresh public data, see [weekday monitoring](reports/strengthening/sterling.md#weekday-monitoring).
The scheduled installation has separate ledgers. No brokerage connection is required.

## Earlier December 2026 research

The [regime stability review](reports/strengthening/regime_stability.md) compares 14 daily series and six monthly series across easing, flat and tightening periods. Every active daily alternative lost money in at least one regime with double spreads. Only nine tightening sessions were observed. Run `make regimes` after restoring the complete study to reproduce the comparison. The [carry and trend study](reports/strengthening/carry_trend.md) ran published carry and trend rules across 16 bond and short-rate futures, at a 20% volatility target. Over 2013 to March 2024 it returned 12.2% a year with a Sharpe ratio of 0.62 (Newey–West p .029) and earned alpha over a long-bond benchmark, including +24% in 2022. It failed the pre-registered deflated Sharpe bar (0.71 against 0.95), and 2014 alone earned two thirds of the gain. Run `make carry-trend`. Scored once on later Interactive Brokers futures prices, it [lost 10.0% of capital](reports/strengthening/carry_trend_ibkr.md) on the six US and Canadian markets from April 2025 to December 2026, a Sharpe ratio of −0.65, and made 4.7% on all 16 markets over April to December 2026. The pre-registered verdict is inconclusive: not positive, but not a significant break from the backtest (p .061). Run `make carry-trend-ibkr`. A [prospective forecast log](research/strengthening/FORECAST_LOG.md) now records the frozen forecast each weekday from fresh Bank of England data, in a hash-chained [ledger](research/strengthening/rate_forecast_ledger.jsonl), and scores it once outcomes are published. The [Kelly rate-forecast test](reports/strengthening/kelly_rate_forecasts.md) judged those forecasts as rate predictions and sized bets by half Kelly. They beat the market forward over 2012–2018 but not over 2019–2026, where they were negatively correlated with outcomes, and the Kelly account lost money in every test sample. The [term-structure model challenge](reports/strengthening/model_challenge.md) tested Nelson–Siegel state-space, macro-finance ridge, Markov-switching and trend forecasts walk-forward over 2011–2026. The pre-registered combination earned about £140 a year per contract on the proxy history, indistinguishable from luck after the deflated Sharpe and multiple-testing checks, and stayed in cash in 2025–2026. No model passed. The [deferred challenge](reports/strengthening/deferred_challenge.md) tested a fixed trend, carry and policy vote on a public 2020–2024 archive and the later broker marks. It profited only in the 2022–2023 tightening and lost in both broker years. The [earlier contract replay](research/strengthening/REGIME_PROTOCOL.md#earlier-ice-contract-replay) accepts additional individual SO3 archives.

The [revised study](reports/strengthening/research_addendum.md) reports the full daily SONIA strategy comparison, the original 16-meeting loss and a test across earlier rate regimes. Open **Relative value → Daily SONIA futures** in the dashboard to explore the evaluation period, candidate rules and assumed costs.

| Simulated net P&L per contract | 2025 development | 2026 through 20 November | 2026 double spread |
|---|---:|---:|---:|
| Policy-rate convergence | −£345.50 | £1,229.50 | £1,179.50 |
| Five-session trend | −£197.50 | £1,000.00 | £687.50 |
| Monthly walk-forward committee | −£743.00 | £282.50 | £95.00 |
| Development selection for 2026 | — | £0.00 | £0.00 |

The development selector chose cash. The most profitable 2026 comparison had an adjusted p of 0.577 and a block interval spanning losses. An earlier monthly OIS proxy for the convergence rule lost £2,400.31 across 188 windows. The [simulation protocol](research/strengthening/DAILY_PROTOCOL.md) documents execution timing, roll costs and inference. The [complete results](outputs/strengthening/tables/daily_metrics.csv) include every failed rule.

Development scoring now requires outcomes published before 2023. The 2,013 crossing predictions remain in the archive with the label `boundary_embargo`. Eight expanded model choices changed. The corrected combination selects the three-month headline CPI ridge forecast and uses persistence for the other 28 pairs. The ledger retains all earlier records. The [monthly sensitivity](outputs/strengthening/tables/post_impact_gva.csv) removes the announcement month's output change and the [event analysis](outputs/strengthening/tables/event_influence.csv) measures dependence on the best and worst meetings.

## Research

- Six macro targets, eleven fixed benchmark/challenger models, current-period and calendar-horizon forecasts, training-only features/scaling, seasonal MASE, paired HAC comparisons and prequential bands. Later v2 comparisons remain secondary.
- Archived core/services inflation, unemployment and earnings; 743 recognised GDP vintage months with ambiguous columns quarantined. An indexed readonly-query SQLite database reconciles with Python as-of selection.
- Committee probabilities, empirical/blend/regime/timely-GDP ablations, reliability/Wilson intervals and paired bootstrap. Current selections use pre-2023 development loss only.
- Confirmed MPC dates, 6,000 policy/parameter paths, matched OIS intervals and basis/premium sensitivities.
- Taylor/smoothed/forward alternatives and 216 calibrated policy-loss cases. These are assumption-conditional scenarios, not estimated welfare-optimal policy.
- Four timestamped official communication pages with dictionary counts/review excerpts, not a validated historical sentiment model.
- Sign-restricted monetary/information shocks, 21 rotations, structural local projections, Bank Rate IV, HAC, Anderson–Rubin sets and placebos. The original quarterly first stage is weak. The monthly addendum improves relevance and measures the remaining uncertainty around output effects.
- Independent DMO/QuantLib gilt checks: 99.56% of 1,375 sampled seasoned dirty prices within £0.01/£100; accrual agreement100%. Stub/source discrepancies remain audited.
- Thirty-month named-instrument reference-price benchmarks: 2s5s, 2s10s, butterfly and front-end duration, both directions/all costs, coupon rights, lagged sizing, funding/borrow, fixed-capital returns and full-revaluation risk.

The development-selected expanded policy challenger has secondary Brier 0.4936/log loss 0.9210 over 31 common decisions, versus simpler base 0.4696/0.8680 and empirical 0.5888/1.0502. More inputs do not consistently improve later performance. Every tested named-gilt direction is negative at the stated1bp halfspread and other assumed costs. All candidates/adverse results remain.

## Deliverables

The current package is under `reports/completion/`: research paper and learning guide (PDF/Markdown); executive and policy memoranda (PDF/Markdown);15-slide chart presentation (PPTX/PDF); formula workbook; technical documentation; model cards;30-item acceptance matrix; internal red-team review and machine-readable validation evidence.

Expanded calculations are in `outputs/completion/tables/`; scope/results in `study_summary.json`. Source hashes are in `data/metadata/manifest.json` and `data/metadata/completion/manifest.json`. Raw/processed data remain local and Git-ignored. `research/completion/forecast_ledger.jsonl` records actual generation times and source/config/code fingerprints.

Original v1 outputs, reports and frozen hashes remain. Its27-decision archived2023+ forecast holdout is unchanged. The 31-decision new matched comparison is a different sample, not a rewritten or fresh confirmatory holdout.

The addendum uses `outputs/strengthening/tables/` and `data/metadata/strengthening/manifest.json`. `make strengthen` reruns its analyses and report using the prior study artifacts and the captured inputs in `data/raw/strengthening/`. `make verify-strengthening` repeats the calculations in a temporary directory and compares every result file by hash. The broker input capture and instrument-level audit are local Git-ignored data.

## Reproduce

Use Python 3.14 with the pinned dependencies. For the complete replay, supply the project root containing the original private archive. The restore command verifies every payload against the existing registration and preserves the original timestamps.

```sh
make setup
make restore ARCHIVE="/path/to/original-project"
make reproduce
make dashboard
```

`make reproduce` rebuilds the original, frozen holdout and expanded calculations, checks the reviewed publication files, then regenerates and verifies the addendum. Release checks require `pdfinfo`. To regenerate publications separately use `make publish` with LibreOffice and renew the visual evidence for the resulting files. The export includes the reviewed publications.

For a public-only replay, `make ingest` and `make extra-data` restore the two public manifests from an ARCHIVE or the registered URLs. A changed response fails verification and requires the archived vintage. Then run `make research`, `make holdout`, `make study` and `make verify-release`. The broker capture is required for `make strengthen` and `make verify-strengthening`. The dashboard can use saved tables without the cache, with snapshot and interval-forward views in place of historical browsing. Release verification requires the full public sources and rejects skipped tests.

## Evidence limits

Software/research release is distinct from unrestricted institutional execution approval. Retrieved archives are not locally captured contemporaneous records; earliest collected targets need not be first releases. Month-labelled GDP vintages use conservative availability. OIS/DMO sources are fitted/revised reference data, with assumed spread/financing/borrow, not executable quotes or fills. Limited samples, weak IV, fixed future macro assumptions and multiple comparisons prevent exceptional-skill or precise causal claims.

The acceptance matrix identifies scoped/unsupported elements: complete historical communications, granular credit/fiscal/energy panels, estimated term premia, executable quote/borrow/collateral/capacity evidence and independent human validation. More database capacity cannot supply those facts. No live account, external publication or monitoring is configured.

MIT applies to code only. Source publications retain their original rights; availability is not a blanket redistribution licence.
