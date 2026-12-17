# Carry and trend across rates futures · 17 December 2026

**This is the first strategy in the project to make money with conventional statistical significance, but it did not pass the pre-registered test.** From January 2013 to March 2024, a portfolio of carry and trend signals across 16 bond and short-rate futures returned 12.2% a year at 19.6% volatility, a Sharpe ratio of 0.62. That is significant at the 5% level and beats a long-only bond benchmark. It stayed positive with double trading spreads and without its best year. It failed one requirement: the deflated Sharpe ratio was 0.71, below the required 0.95, so the result could still be luck given the number of designs tried. Two thirds of the gain came in 2014, and the worst loss from a peak was 47% of capital.

The [protocol](../../research/strengthening/CARRY_TREND_PROTOCOL.md) fixed the markets, rules, sizing, costs and pass conditions before any return was computed. The code, its tests and the input checksums were committed before the single scoring run. Nothing was changed afterwards.

## Design

- **Markets (16):** government bond futures for Germany (Schatz, Bobl, Bund, Buxl), France, Italy, the UK, Japan, Canada and the US (2-, 5-, 10- and 20-year), plus SOFR, Euribor and SONIA short-rate futures. Prices are the pinned pysystemtrade history, which ends on 28 March 2024.
- **Trend:** four moving-average crossovers, from 8/32 to 64/256 days, scaled by each market's volatility. These follow time-series momentum (Moskowitz, Ooi and Pedersen).
- **Carry:** the annualised price gap between the held contract and the next contract, divided by volatility. This follows Koijen, Moskowitz, Pedersen and Vrugt.
- **Combined forecast:** half carry and half trend. Scaling, diversification multipliers and market weights are all estimated from earlier years only.
- **Sizing:** 20% annual volatility target, which is half Kelly for an expected Sharpe ratio of 0.4. Positions are inversely proportional to each contract's volatility and only trade when more than 10% away from their target.
- **Costs:** the configured spread and commission on every contract traded, and on both legs of every roll.

## Results, 2 January 2013 to 28 March 2024

Returns are a share of fixed capital per year, not compounded. Drawdown is the largest fall from a peak, as a share of capital.

| Portfolio | Return | Volatility | Sharpe | Max drawdown | Newey–West p | Bootstrap p | Deflated Sharpe (10 / 100 trials) | Without best year |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **Combined** | **12.2%** | 19.6% | **0.62** | 47% | **0.029** | 0.028–0.032 | **0.71** / 0.34 | +50% |
| Combined, double spread | 10.6% | 19.6% | 0.54 | 51% | 0.049 | 0.048–0.051 | 0.61 / 0.25 | +34% |
| Trend only | 12.6% | 22.6% | 0.56 | 46% | 0.053 | 0.041–0.056 | 0.63 / 0.26 | +82% |
| Carry only | 7.9% | 19.2% | 0.41 | 69% | 0.098 | 0.097–0.104 | 0.43 / 0.13 | −5% |
| Always long, same sizing | 4.8% | 18.4% | 0.26 | 107% | 0.221 | 0.207–0.225 | 0.25 / 0.05 | −2% |

Bootstrap p-values span circular blocks of 5, 10 and 20 days.

| Requirement | Result | Passed |
|---|---|:---:|
| Net Sharpe ratio above zero | 0.62 | ✓ |
| Newey–West p below .05 | 0.029 | ✓ |
| Bootstrap p below .05 at all three block lengths | 0.028–0.032 | ✓ |
| Deflated Sharpe ratio at least .95 against 10 trials | 0.71 | ✗ |
| Positive with double spreads | +123% over the period | ✓ |
| Positive without its best year | +50% | ✓ |
| **Profitable under the protocol** | | **✗** |
| Alpha against always long: intercept p below .05 | 9.5% a year, p 0.039, beta 0.56 | ✓ |

## Year by year

| Year | Combined | Trend | Carry | Always long |
|---|---:|---:|---:|---:|
| 2013 | −14.5% | −17.9% | −7.5% | −13.1% |
| 2014 | **+91.7%** | +64.5% | +96.0% | +58.6% |
| 2015 | +8.7% | −7.1% | +20.8% | +10.3% |
| 2016 | +14.0% | +22.1% | +2.2% | +13.5% |
| 2017 | −11.7% | −24.8% | +1.2% | +2.9% |
| 2018 | +11.4% | +6.1% | +11.4% | +9.2% |
| 2019 | +49.5% | +64.4% | +20.9% | +32.6% |
| 2020 | +7.5% | +7.4% | +4.4% | +30.0% |
| 2021 | **−32.7%** | −11.1% | −42.1% | −32.4% |
| 2022 | **+23.6%** | +63.0% | −26.0% | −54.7% |
| 2023 | −4.7% | −10.2% | +2.1% | +6.8% |
| 2024 to March | −1.6% | −10.2% | +7.7% | −7.6% |

The strategy behaved as the theory predicts:

- **Trend and carry protect each other.** In 2022, as rates rose sharply, a long bond position lost 55%. Carry lost 26% and trend made 63%, so the combination gained 24%.
- **Carry carries the bond-rally risk.** Carry was long in 81% of market-days from 2013 to 2020, and its beta to the long-only benchmark is 0.73. It lost 42% in 2021, when yields began to rise, and 26% more in 2022.
- **The gains are concentrated.** The 2014 European bond rally, when Bund yields fell from about 1.9% to 0.5% and Italian yields roughly halved, earned 92% of capital. That is 65% of everything the combined portfolio made in the period. Without 2014 it earned 4.7% a year, a Sharpe ratio of 0.25.

## Where the money came from

Over 2013–2024, as a share of capital:

| Market | Combined | Costs | Market | Combined | Costs |
|---|---:|---:|---|---:|---:|
| Bobl | +23.2% | 1.2% | US 20-year | +13.1% | 0.4% |
| Euribor | +20.5% | **10.0%** | SONIA | +4.2% | 0.2% |
| BTP | +20.0% | 0.3% | Buxl | +3.4% | 0.1% |
| OAT | +19.1% | 0.5% | Gilt | +2.7% | 0.3% |
| Bund | +17.3% | 0.4% | Canadian 10-year | +2.1% | 0.4% |
| JGB | +14.7% | 1.1% | US 10-year | +2.0% | 0.5% |
| Schatz | +0.7% | 3.0% | US 2-year | +0.5% | 1.7% |
| SOFR | −0.7% | 1.6% | US 5-year | −1.6% | 0.5% |

European and Japanese markets earned most of the return. The US short end was flat after costs: carry there lost money as the Federal Reserve repeatedly raised rates. Total costs were 22% of capital over 11 years, about 2% a year, and Euribor alone accounted for 10% because its spread is large relative to its volatility.

The longer history from 1979 is stronger, with a Sharpe ratio of 0.76 and an alpha p-value below 0.001. But it is dominated by the 40-year bond bull market and was never a clean test.

## Can it actually be traded?

- **Capital.** With whole contracts, Sharpe ratios were 0.61 at £1 million and 0.62 at £10 million. At £1 million the typical Buxl position is a quarter of a contract and the JGB and US 20-year positions about one, so those markets are mostly flat or a single lot. Smaller accounts lose more markets this way; they were not tested.
- **Risk.** At a 20% volatility target the strategy lost 33% in 2021 and 47% from its peak. A 10% target would roughly halve the return and the drawdowns.
- **Execution.** Positions trade at the same close that produces the signal. The cost of a one-day delay was not tested.

## What this does and does not show

Four things count against taking the Sharpe ratio of 0.62 at face value:

1. **It failed its own multiple-testing bar.** The deflated Sharpe ratio is the probability that the true Sharpe ratio beats the best result expected from 10 worthless strategies. It was 0.71; the protocol required 0.95. Against all 100 rules recorded in the project, it falls to 0.34.
2. **Hindsight in the setup.** The markets were chosen for current liquidity, I knew that trend did well in 2014 and 2022, and spreads are today's, which may flatter 2013.
3. **No data after March 2024.** The pinned price history stops there, so no genuinely unseen period has been scored.
4. **One huge year.** Removing 2014 leaves a Sharpe ratio of 0.25.

The case in its favour is that nothing was fitted to returns, every rule comes from published work, and the result agrees with long published track records for these premia: positive, modest, with long flat or losing spells. Unlike every earlier study here, it earned alpha against simply owning bonds, made money in 2022 and survived double costs.

The obvious next test is April 2024 to December 2026, scored with the same frozen code on fresh futures prices. That is 2¾ years of data the design has never seen.

Reproduce with `make carry-trend`. Outputs are in `outputs/carry_trend/`; inputs are verified against `research/strengthening/carry_trend_inputs.json`.
