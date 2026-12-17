# Rate forecasts with Kelly sizing · 17 December 2026

**The forecasts did not predict rates after 2019, and Kelly sizing lost money.** From 2019 to 2026 the model's forecasts of SONIA forward moves were less accurate than the market's own forward, and were negatively correlated with what happened. A £100,000 account sized by half Kelly fell to £54,080 on the 2019–2024 proxy, and lost £11,382 in 2025 and £2,302 in 2026 on the named ICE contracts.

The [protocol](../../research/strengthening/KELLY_PROTOCOL.md) fixed every choice using 2012–2018 only and was committed before the test was scored. The forecasts are the frozen equal-weight combination from the [term-structure challenge](model_challenge.md).

## Does it predict rates?

The target is the move in the SONIA forward 91 to 182 days ahead over the next 21 sessions. The benchmark is the market forward, which implies no change and is the forecast any trader can already see.

| Period | Pairs | R² vs market | Model RMSE | Market RMSE | Direction hit rate | Correlation | Clark–West p |
|---|---:|---:|---:|---:|---:|---:|---:|
| Development 2012–2018 | 1,727 | 0.095 | — | — | 65.5% | 0.30 | 0.001 |
| **Test 2019–2026** | 1,910 | **−0.090** | 22.46 bp | 21.51 bp | 46.7% | −0.31 | 0.883 |
| 2019 | 253 | 0.114 | 5.10 bp | 5.42 bp | 72.7% | 0.47 | <0.001 |
| 2020 | 254 | −0.007 | 13.37 bp | 13.32 bp | 51.2% | 0.33 | 0.656 |
| 2021 | 253 | −0.059 | 11.88 bp | 11.54 bp | 46.2% | 0.03 | 0.636 |
| 2022 | 250 | −0.136 | 47.58 bp | 44.63 bp | 38.0% | −0.47 | 0.878 |
| 2023 | 251 | −0.047 | 26.45 bp | 25.85 bp | 39.0% | −0.24 | 0.626 |
| 2024 | 228 | −0.007 | 10.70 bp | 10.66 bp | 56.1% | −0.51 | 0.445 |
| 2025 | 216 | −0.026 | 10.49 bp | 10.35 bp | 29.2% | −0.56 | 0.996 |
| 2026 | 205 | −0.016 | 20.27 bp | 20.11 bp | 37.6% | −0.47 | 0.990 |

The model predicted rates during the near-zero-rate years, when markets repeatedly priced rate rises that did not come. It kept predicting well through 2019. From 2020 it was worse than the market forward every year. It turned at the wrong times: in 2021 it was mostly positioned against the first rises, and in 2023–2025 it kept expecting rises after rates had peaked.

## Kelly sizing

Positions are half Kelly: the forecast divided by the variance of a 21-session move, from an exponentially weighted volatility estimate. Bets shrink when volatility rises or the forecast is small, and are capped at one contract per £2,000 of capital.

| Sample | Start | End | Annual growth | Sharpe | Max drawdown | Double spread | Excluding best month |
|---|---:|---:|---:|---:|---:|---:|---:|
| Proxy 2019–2024 | £100,000 | £54,080 | −9.9% | −0.34 | 56.6% | −£56,303 | −£76,641 |
| ICE 2025 | £100,000 | £88,618 | −13.3% | −2.49 | 12.2% | −£12,520 | −£12,045 |
| ICE 2026 | £100,000 | £97,698 | −2.6% | −0.70 | 4.6% | −£2,702 | −£5,052 |

On the proxy, 2019 gained £10,997. Then 2021 lost £39,039 while the average position was 45 contracts, and 2023 lost £15,981 while short 99% of the time as rates peaked.

The sizing behaved as designed in 2022. Volatility rose sharply, the average position fell to five contracts and the year made £4,137 despite wrong-way forecasts. Sizing limits damage. It cannot make a wrong forecast profitable.

The deflated Sharpe ratio against 100 trials is 0.001, and block bootstrap p-values are 0.73–0.76. Every profitability requirement failed. [Pass checks](../../outputs/kelly/verdict.csv)

## Development and test

Over 2012–2018 the same rules turned £100,000 into £215,957, 11.9% a year with a 0.83 Sharpe ratio. The test result is the reverse. Development evidence came from one rate regime and did not carry into the next. Variants that looked weaker in development, such as the stacked and macro-augmented forecasts, were not chosen. Changing the model now in response to the test would turn the test years into development data and leave no clean evidence.

## Also fixed

The term-structure study's committed outputs had extended the proxy history into 2025–2026 because a loop variable overwrote the end date. The report's figures were from the correct run and are unchanged. The outputs now match them, and a test covers the date window.

[Development comparison](../../outputs/kelly/development.csv) · [Accuracy](../../outputs/kelly/accuracy.csv) · [Growth](../../outputs/kelly/growth.csv) · [Years](../../outputs/kelly/annual.csv) · [Deflated Sharpe and bootstrap](../../outputs/kelly/overfitting.csv) · [Month-end positions](../../outputs/kelly/positions.csv)

Run `make kelly` after restoring the study.
