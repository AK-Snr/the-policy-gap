# Sterling forecasts and a funded portfolio · 20 December 2026

Freeze the design and implementation before calculating historical scores. No refitting
choices, replacing the test dates or choosing the best portfolio after seeing the scores.
Earlier work used these UK rate regimes. This is a historical replay, even for the new
fund prices. During input selection we inspected source coverage, missing values,
distribution availability, trading volume and extreme single-day quotes. Neither
future data nor a live execution history exists yet.

## Data and information

Use [Bank of England OIS archives and latest workbook](https://www.bankofengland.co.uk/statistics/yield-curves)
and [Bank Rate IUDBEDR](https://www.bankofengland.co.uk/boeapps/database/Bank-Rate.asp).
The origin is the curve date. Use only information dated through that origin and
release the estimate the following trading day after close. The Bank aims for
publication by noon on that next business day. This is an assumption about past
availability. Store actual UTC capture times in the new prospective ledger.

Use London daily closes in GBP (convert pence) from Yahoo Finance charts, starting
January 2014. Use positive-volume common sessions, without backfilling a price.
In particular a zero-volume SWDA USD-like quote on 24 October 2025 is ineligible.
Use the issuer's ex-date distributions, including those missing from vendor history.
Accumulate income on excluded dates through the next usable close. Compare bond fund
total returns to issuer reinvested NAV histories as a quality check. The fixed universe
is [UK gilts](https://www.ishares.com/uk/individual/en/products/251806/IGLT),
[index-linked gilts](https://www.ishares.com/uk/individual/en/products/251717/INXG),
[sterling corporate bonds](https://www.ishares.com/uk/individual/en/products/251839/SLXX),
[global shares](https://www.ishares.com/uk/individual/en/products/251882/SWDA) and
[physical gold ETC](https://www.ishares.com/uk/individual/en/products/258441/SGLN).
This choice has survivorship and hindsight risk. The last two have currency exposure.
Pin raw file hashes. Keep raw data and detailed paths private.

## Fixed forecasts

- Bank Rate on the calendar date 91 days from the curve, using the last effective
  rate on that date. Benchmark today's Bank Rate and a simple 61-to-122-day OIS
  forward. The model adjusts the forward for the typical short-end basis, learns
  residuals with a regularised linear model and shrinks modestly towards persistence.
  Report 80% empirical intervals, up/hold/down probabilities and decision accuracy
  with a 12.5 bp deadband. Include accuracy conditional on actual moves.
- Retain the difficult original target, the fall in the same 91-to-182-day SONIA
  forward over 21 curve sessions, relative to no change. Predict a volatility-scaled
  move from the policy gap, curve shape, prior rate changes and momentum. No P&L
  credited for a change already observed by execution.
- For each fund, forecast next 21 sessions' annualised root mean square return and
  excess return, beginning at the next close. Combine a multi-scale log volatility
  regression and exponentially weighted risk. Compare risk to the last 21 days
  and EWMA, returns to cash. Use risk-scaled trend, policy forecasts and a pooled
  return regression shrunk to modest strategic risk premia. The no-policy control
  omits policy features and overlays. All regressions refit every 21 observations
  using only matured targets, two-year half-life, ridge penalty and capped predictions.
  Calculate bands and probabilities using only earlier matured forecast errors.
- Warm up on all earlier history. Evaluate all eligible origins from 2 January 2019
  through the latest complete outcomes. Report annual performance and 2025 onward
  separately. The first capture uses data available on 20 December 2026.

## Paper portfolios

Start with £100,000. Primary investment test uses the three bond funds. Report
the five-asset portfolio separately. Long only, no borrowing, up to 40% in any
one asset. Tilt equal capital budgets with forecast reward per unit of risk.
Scale down to 7% estimated annual risk via trailing correlations and forecast risk.
Cash earns Bank Rate less 25 bp, ACT/365. Rebalance every 21 common sessions from
the first evaluation signal. Only trade at the following common close. Positions
drift between trades. Charge 10 bp per side including entry and final exit, stress
at 20 bp. Fractional total-return units, reinvested distributions, no tax or
individual account constraints. This is a model of costs and fills. Compare with
fully invested equal weights, the matched no-policy rule, and cash.

## Judgement

Measure skill as 1 minus model squared error divided by benchmark squared error.
Require positive skill and a one-sided paired loss p below .05 after Bonferroni
across the four forecast targets (Bank Rate, SONIA, risk, excess returns), against
each listed benchmark. Use Newey-West at 90 lags for Bank Rate and 42 otherwise,
pooling funds by date before inference. Also show raw scoreboard and interval
coverage. Overlap means thousands of origins represent far fewer independent bets.
For each book require positive stressed profits in both 2019–24 and 2025 onward,
positive stressed excess over cash after deleting the best month, and positive
daily excess over cash, equal weight and no-policy at adjusted p below .05
(two books, 42 lags). Require a deflated Sharpe probability of .95 vs 100 trials
on daily cash-relative returns. None of these tests removes historical selection.
Continue logging on fresh dates only. Never revise old forecasts. Report initial
prospective diagnostics after maturation and withhold a prospective verdict until
at least 252 distinct matured origins. No orders or deployment.
