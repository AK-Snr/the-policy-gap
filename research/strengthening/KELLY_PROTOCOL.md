# Rate forecasts with Kelly sizing · 17 December 2026

Freeze before scoring the test period. The [term-structure challenge](MODEL_PROTOCOL.md) traded a fixed single contract past a cost hurdle. This study judges the same forecasts as rate predictions and sizes positions by fractional Kelly, so the bet adjusts to the forecast and current volatility.

## Development, 2012–2018

All design choices below used forecasts and proxy marks with signals up to 31 December 2018 only. The test period is 2019 to November 2026. The one-contract results for 2019–2024 from the earlier study were already observed. The forecasts themselves are unchanged from that frozen study.

Forecast variants compared on development:

| Variant | Out-of-sample R² vs market | Direction hit rate | Clark–West t | Half-Kelly growth a year |
|---|---:|---:|---:|---:|
| Equal-weight combination | 0.095 | 0.655 | 3.16 | 11.9% |
| Expanding calibration of the combination | 0.023 | 0.655 | 3.40 | 12.2% |
| Ridge stack of the four forecasts | 0.020 | 0.664 | 3.03 | 11.7% |
| Ridge stack with real-time CPI, unemployment and pay | −0.057 | 0.605 | 1.82 | 5.2% |
| Combination shrunk by trailing 252-pair calibration | 0.061 | 0.655 | 3.69 | 7.1% |

Sizing variants on the equal-weight combination: Kelly fractions of 0.25 and 0.5 and rebalancing bands of 25% and 50%. Half Kelly with a 50% band had the highest growth, 11.9% a year with a 0.83 Sharpe ratio and an 18% maximum drawdown. That makes eight development configurations in total. The development window starts on 1 March 2012, when the stacked variants first had 250 known pairs. The margin cap bound on 79% of development sessions because daily volatility was often below 1 bp.

## Frozen model

- **Forecast.** The equal-weight combination from the term-structure study: the expected fall in basis points of the forward 91 to 182 days ahead over 21 sessions.
- **Volatility.** An exponentially weighted variance of daily changes in that forward, decay 0.94, from curves available at the signal, with a floor of 0.25 bp a day. Scale by 21 for the horizon.
- **Kelly sizing.** Target contracts = 0.5 × wealth × forecast ÷ (£25 × 21-session variance), truncated to whole contracts. Cap at one contract per £2,000 of wealth. Trade to the target only when it moves by at least half the current position (and at least one contract), changes sign or the contract rolls. A roll closes the old contract and opens the new one.
- **Costs and capital.** One 0.005 tick and £2 per contract round trip, stressed to two ticks. Each sample starts with £100,000 and compounds.

## Test and requirements

Samples: proxy marks for entries from 2 January 2019 to 26 November 2024, and the named ICE contract marks in 2025 and 2026 separately, with the sessions and roll rules of the daily study.

**Rate prediction.** Pair each forecast with the realised 21-session fall of its target forward, for curve dates from 1 January 2019 whose outcomes are known. The benchmark is the market forward itself, which implies no change. Report out-of-sample R², RMSE and MAE against that benchmark, direction hit rate, correlation, calibration slope and a one-sided Clark–West test with Newey–West errors at 20 lags. Report each calendar year. The forecasts predict rates if R² is above zero and the Clark–West p is below .05 over the whole test.

**Profitability.** The model is profitable only if every sample has positive net P&L with double spreads and stays positive after removing its best month. On the proxy, the daily return series must also have a deflated Sharpe ratio of at least .95 against 100 null trials with sampling variance 1/T, and a circular block bootstrap p below .05 at each of 5, 10 and 20 session blocks with 4,000 draws. One hundred trials covers about 33 earlier recorded rules, these eight configurations and unrecorded research. Also report 1,000 trials, annual growth, Sharpe ratio, maximum drawdown, average and largest positions, costs and each year.

Score once. No forecast, sizing, cost, sample or threshold changes after scoring.
