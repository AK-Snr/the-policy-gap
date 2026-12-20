# SONIA with fewer trades · 20 December 2026

Freeze before evaluating a single new forecast and execution rule. The earlier
2025 and 2026 outcomes are already known. Replays on those dates are diagnostics.
No selection from the results and no rerun with altered inputs or parameters.

## Forecast

Predict the 21-session change in the same quarterly SONIA forward, from the
second close after the origin. Use the existing dated forward, publication lag
and contract calendar. Estimate the short SONIA–Bank Rate spread from the trailing
63 sessions of fitted one-month overnight forwards. Use three predictors for
prospective repricing: the gap to the implied flat policy path, the same contract's
five-session price change, and an intercept. Scale both signals and outcomes
using the existing 21-session risk estimate and cap the predictor inputs at
three standard deviations. Fit a zero-prior expanding ridge with a minimum of
252 matured origins, penalty 12 and each window weighted 1/21. Clip training
outcomes at 2.5 risk units and forecasts at 0.5 as in the revised model. This
reduces the number of features and avoids refitting to futures test P&L.
Allow an extra session after outcome maturity for curve publication.

## Execution and costs

At the first eligible close of each London trading week, open or reverse a
position only if the forecast clears 1.08 bp. At that weekly review, exit an
existing position if the signal changes sign. Close immediately on delivery
changes. Reopen only at an eligible weekly review. Count both sides of every
roll and reversal and flatten at the end of each sample. Only same-delivery
marks enter each daily return.

Charge one standard 0.005 spread (£12.50) plus £2 in round-trip fees. The smaller
front-month tick applies late in the accrual period and does not apply to this
deferred execution schedule. Retain fee-only and double-spread stress cases.
No midpoint fills, passive orders, benchmark substitution or fee optimisation.
To isolate the execution rule, replay both forecasts with daily and weekly
review on identical dates. Retain all four columns and both rate regimes.

## Evaluation

Use the original known windows and controls, with the original windows starting
flat. Treat missing contract/dates as unavailable. If a new provider supplies
historical data, record identity, accrual date, volume, precision and close/settle
convention. Price comparisons and P&L use a single convention and source within
each independently scored segment. A vendor change does not create a fresh time
holdout, and data coverage determines the dates.

Report 21-session RMSE against unchanged and the previous revised forecast, and
compare P&L with flat, long, short and the frozen daily rule. Keep the original
adjustment for overlapping outcomes. The cost comparison is a diagnostic across
four displayed combinations. Joint confirmation requires positive skill and
adjusted p below .05 against both references, positive net and double-spread P&L
against every control with adjusted p below .05, positive net without the best
month, and at least 20 active days with positive double-spread P&L per policy
regime. Confirm only with timestamped forward forecasts and previously unseen
same-contract prices. Keep the existing paper ledger intact.

## Exchange settlement extension

Use the official ICE Clear Europe final financial risk arrays. Type 40 identifies
SO3 and its price scale, type 50 specifies the named accrual month, and type 60
contains its settlement input. Test calendar 2022 (tightening), calendar 2024
(another year of exchange settlements) and 9 November to 18 December 2026
(extension from the first complete trading week after the broker gap). The
archived OIS dates still establish the delayed signals. The last exit can use
the next day's exchange settlement when the forecast already existed. Record
archive provenance and never interpolate missing prices. Interpret the simulation
array settlements as marks, with no intraday price and liquidity assumptions.
Report the symmetric cost sensitivity in all samples. A short extension with
few matured 21-session outcomes cannot establish significance.
