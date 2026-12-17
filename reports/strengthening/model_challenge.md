# Term-structure model challenge · 17 December 2026

**No model passed.** The pre-registered combination earned £1,926.69 per contract over 14 years of proxy history. That is about £140 a year, with an annualised Sharpe ratio of 0.14 and an adjusted p of 0.842. It lost money once its best month was removed and during tightening periods. In 2025 and 2026 none of its forecasts exceeded the trading hurdle, so it stayed in cash.

The [protocol](../../research/strengthening/MODEL_PROTOCOL.md) was committed before any market result was computed, together with three implementation notes recorded during synthetic-data testing. Nothing was changed after scoring.

## Models

All five forecast how far a SONIA forward will fall over the next 21 sessions. Each is re-estimated walk-forward and uses only curves published by the signal close.

- **Dynamic Nelson–Siegel state space.** Level, slope and curvature of the OIS curve follow a discrete Ornstein–Uhlenbeck process, filtered with a steady-state Kalman gain.
- **Macro-finance ridge.** Forward minus Bank Rate, the one-year forward slope and the 91-day policy change, with heavy shrinkage.
- **Markov-switching drift.** A two-state hidden Markov model of daily forward changes, fitted by expectation–maximisation.
- **Calibrated trend.** Three volatility-normalised moving-average crossovers, scaled to basis points by regression.
- **Combination.** The equal-weight mean of the four. This was the only candidate.

## Results

Net figures use one tick and £2 per round trip. "Double" doubles the spread.

| Model | Proxy net | Proxy double | Excluding best month | Adjusted p | Deflated Sharpe (50 trials) | 2025 | 2026 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Combination | £1,926.69 | £1,414.19 | −£691.06 | 0.842 | 0.036 | £0 | £0 |
| Nelson–Siegel | £902.41 | £14.91 | −£1,605.20 | 0.951 | 0.020 | £0 | £0 |
| Macro ridge | £1,181.73 | £869.23 | −£1,546.17 | 0.922 | 0.024 | £0 | £0 |
| Markov drift | −£178.85 | −£878.85 | −£3,018.03 | 1.000 | 0.010 | £0 | £0 |
| Trend | −£337.26 | −£387.26 | −£407.38 | 1.000 | 0.001 | £0 | £0 |
| Always long | −£178.85 | −£878.85 | −£3,018.03 | 1.000 | — | £90.00 | −£245.50 |
| Always short | −£1,445.15 | −£2,145.15 | −£4,173.05 | 1.000 | — | −£235.00 | £129.50 |

The proxy history runs from February 2011 to 26 November 2024, 3,488 sessions. The combination made 41 round trips. Its largest drawdown was £4,869.60, more than twice its total profit. It gained in 2011, 2014–2019 and 2024 and lost £1,047 in 2022. Across regimes it made £567.70 when easing and £1,876.60 when flat, both after double spreads, and lost £1,030.10 when tightening.

The Markov model's forecast was almost always positive, so under the hysteresis rule it stayed long throughout and matches the always-long benchmark. Trend forecasts rarely reached the 2.16 bp hurdle. Only 102 of 3,488 sessions were active.

**Overfitting checks.** To clear the deflated Sharpe test against 50 trials, a strategy needed a daily Sharpe ratio above 0.0385, about 0.61 a year. The best model reached 0.14 a year. Combinatorially symmetric cross-validation across the five models gave a **probability of backtest overfitting of 0.50**. Choosing whichever model looked best in one half of the history was no better than a coin flip at picking a top-half model in the other half.

**Broker years.** The models' forecasts fell sharply as rates settled. In 2025–2026 the largest absolute combination forecast was 0.67 bp, against a hurdle of 2.16 bp. Every model stayed flat, so it failed the requirement of a positive double-spread result. The last forecast, for 18 November 2026, is 0.25 bp: no position.

## How good the proxy is

Over the 439 broker sessions, the dated-forward proxy's daily moves correlate 0.92 with the named ICE contract marks, and 0.99 by month. Daily volatility is 3.09 bp against 2.89 bp. The proxy has no bid–ask spread, so costs are charged as in the futures study. [Proxy validation](../../outputs/term_models/proxy_validation.csv)

## What this means

These are standard forecasting models for the yield curve. Over 14 years they produced small gains that were indistinguishable from luck after costs and did not survive the 2022 tightening. Trying more variants on the same history would raise the number of trials and the deflated Sharpe hurdle with it. A credible next step needs new evidence: forecasts recorded in advance and scored on later data, plus genuine execution costs.

[Scores](../../outputs/term_models/scores.csv) · [Pass checks](../../outputs/term_models/verdict.csv) · [Deflated Sharpe](../../outputs/term_models/overfitting.csv) · [Overfitting probability](../../outputs/term_models/pbo.csv) · [Regimes](../../outputs/term_models/breakdown.csv) · [Years](../../outputs/term_models/annual.csv) · [Daily forecasts](../../outputs/term_models/forecasts.csv)

Run `make models` after restoring the study. All eight tables reproduced byte-for-byte across two runs.
