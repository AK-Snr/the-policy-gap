# Prospective rate forecast log · from 17 December 2026

The term-structure forecasts beat the market forward over 2012–2018 and failed over 2019–2026. Every historical year has now been used. This log tests the same frozen model only on data that did not exist when it was fixed.

## What is recorded

Run `make forecast-record` once each weekday. Each run:

1. Picks the most recent weekday whose 17:00 UTC information cutoff has passed. That is the signal.
2. Downloads the Bank of England OIS curve archives and Bank Rate into a new ignored folder under `data/raw/forecast_log/`.
3. Keeps the frozen curve history to 20 November 2026 unchanged and adds only later dates from the download.
4. Checks that the pipeline still reproduces the frozen study's forecast for 18 November 2026 exactly. Otherwise it stops.
5. Runs the frozen models with the backtest's information rule and refit schedule, and appends one record to [rate_forecast_ledger.jsonl](rate_forecast_ledger.jsonl).

A record holds the signal, recording time, curve used, Bank Rate, the target forward's dates and current rate, all five forecasts in basis points, the implied forward in 21 sessions, the volatility forecast, the half-Kelly position per £100,000, the input file hashes and the code commit. Each line carries the SHA-256 of the line before it, so `make forecast-verify` detects any later edit or deletion. A signal is recorded once. Missed days stay missing and are never backfilled.

## How it will be judged

`make forecast-score` scores every record whose outcome curve, 21 sessions after its curve date, has been published:

- **Rate prediction**, as in the [Kelly protocol](KELLY_PROTOCOL.md): out-of-sample R² against the market forward, RMSE and MAE, direction hit rate, correlation, calibration slope and a one-sided Clark–West test with Newey–West errors at 20 lags. If holidays make two signals share a curve, only the first counts.
- **Paper Kelly account**: £100,000 sized by the logged half-Kelly targets on the dated-forward proxy marks, with the Kelly study's costs and rebalancing rules. A session with no logged signal is flat.

Interim scores are for monitoring only. The first judgement uses the first 252 scored forecasts, about a year of logging plus a month for outcomes. The forecasts pass if R² is above zero and the Clark–West p is below .05. The paper account must also be positive with double spreads. Changes to the model start a new log. They never edit this one.
