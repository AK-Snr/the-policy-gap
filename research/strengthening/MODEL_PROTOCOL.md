# Term-structure model challenge · 17 December 2026

Freeze before scoring. This study replaces fixed direction rules with four forecasting models of the next month's SONIA forward move and one equal-weight combination. Every model is re-estimated walk-forward and sees only information available at each signal. The broker marks for 2025–2026, the public SO3 archive and the fitted OIS history have all been examined in earlier studies, so the results are exploratory. A pass would justify new prospective tests and execution data, not capital.

## Information and target

Use the Bank of England fitted OIS curves from 2 January 2009. At each signal close, use the latest curve whose `available_at` is at or before 17:00 UTC on the signal date, and the last Bank Rate before the signal date. Read continuously compounded zero rates by linear interpolation in maturity, holding the shortest rate flat below one month. A dated forward is the simple ACT/365 rate between two dates, from those zeros.

The common forecast target is the fall in basis points of the dated forward for the period from 91 to 182 days after the curve date, over the next 21 curve sessions. A fall is a gain for a long futures position. A training row becomes usable once the curve that ends its target is available before the signal.

## Models

1. **Dynamic Nelson–Siegel state space.** Level, slope and curvature loadings with a fixed decay of 0.7308 per year, the Diebold–Li value. Measure zeros at 0.25, 0.5, 0.75, 1, 1.5, 2, 2.5, 3, 4 and 5 years. The factors follow a daily VAR(1), the discrete form of a multivariate Ornstein–Uhlenbeck process. Estimate it in two steps on all usable history: cross-sectional least squares, then VAR least squares with measurement and state covariances from the residuals. Filter with the steady-state Kalman gain from the discrete algebraic Riccati equation. The forecast is the model forward now minus the model forward for the same dates projected 21 sessions ahead. Pricing residuals are assumed to persist. Re-estimate at the first signal of each month.
2. **Macro-finance ridge regression.** Predict the target from the forward minus Bank Rate, the one-year forward slope (forward starting 456 days ahead minus the target forward) and the 91-day Bank Rate change. Divide each by 25 bp and clip to ±4. Standardise with training moments, keep an unpenalised intercept, and shrink slopes with a ridge penalty equal to a quarter of the training rows. Re-estimate monthly.
3. **Markov-switching drift.** A two-state Gaussian hidden Markov model of daily changes in a dated forward starting 91 days after the previous curve date. Fit by expectation–maximisation from quantile starting values, with at most 500 iterations and a log-likelihood tolerance of 1e-6. Re-estimate at the first signal of each calendar year and filter every day with those parameters. The forecast is minus the summed state means expected over the next 21 sessions from the filtered state probabilities.
4. **Calibrated trend.** Accumulate the same dated daily changes into an index. For exponential moving average pairs with spans (8, 24), (16, 48) and (32, 96), divide the fast-minus-slow difference by the 63-session standard deviation of the index, then by the 252-session standard deviation of that ratio. Apply the response z·exp(−z²/4)/0.89 and average. Calibrate it to basis points with a no-intercept least-squares slope on usable history, re-estimated monthly.
5. **Combination, the primary candidate.** The equal-weight mean of the four forecasts. No weights are estimated.

Each model needs two years of usable training rows. Its forecast in basis points is divided by a hurdle of 2.16 bp, the cost of two double-spread round trips. Enter at an absolute value of at least one and exit when the sign changes, with the existing hysteresis rule. Hold at most one contract.

## Markets and costs

- **Proxy history.** The first quarterly SONIA accrual period starting strictly after entry, priced as a dated OIS forward from that start to the next quarterly start on each session's own curve. Entries from 4 January 2011 to the last session before 27 November 2024. This is a fitted-curve proxy with no bid–ask data.
- **Broker futures.** The daily study's panel of named ICE contracts, 2025 and 2026 separately, with identical sessions, roll accounting and exclusions.

Use £25 per basis point, £2 round-trip fees and one 0.005 tick, with double-spread stress. Compare the five forecasts with always long, always short and cash.

## Inference and requirements

Report the existing paired circular block maximum test across all eight series with 5, 10 and 20 session blocks and 4,000 draws, by sample. Also report:

- **Deflated Sharpe ratio** of the daily net returns on the proxy history, with skewness and kurtosis, against the expected maximum of 50 independent null trials with sampling variance 1/T. Fifty covers about 28 recorded earlier rules, this study's five and unrecorded research. Also report 100 and 1,000 trials.
- **Probability of backtest overfitting** by combinatorially symmetric cross-validation across the five forecasts on the proxy history: 16 equal chronological blocks, all 12,870 half splits, selection by in-sample Sharpe ratio.

The combination passes only if all of the following hold. On the proxy history: worst adjusted p below .05, positive net with double spreads, positive after removing the best month and the best day, a deflated Sharpe ratio of at least .95 with 50 trials, and positive double-spread net in easing, flat and tightening periods with at least 20 active sessions each. In each broker year separately: positive double-spread net and positive net after removing the best month. The broker years are too short for the family-wise test to have much power. Report their adjusted p anyway and state whether the stricter earlier standard, adjusted p below .05 in every sample, also holds.

Report every model and result. No parameter, threshold, sample or trial count changes after scoring.

## Implementation notes before scoring

Recorded while writing tests on synthetic data, before any market result was computed.

- The two-year training requirement means the last usable target row is at least 730 days after 2 January 2009. Usable targets end about 21 sessions before each signal, so the first forecast arrives in early 2011. The proxy history starts at the first entry whose signal has every forecast, rather than exactly 4 January 2011.
- The Nelson–Siegel projection needs a calendar length for 21 sessions. Use the median calendar days spanned by the usable target rows at each refit.
- The hidden Markov model is first fitted at the first forecast signal and then at the first signal of each later year.
