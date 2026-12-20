# Carry and trend on later IBKR prices · 18 December 2026

**The frozen carry and trend strategy lost money on its first unseen prices.** On the six US and Canadian markets with IBKR history from 2025, it lost 10.0% of capital from April 2025 to 16 December 2026, a Sharpe ratio of −0.65. By the pre-registered rules the verdict is **inconclusive**. The return was not positive, but the loss is not large enough to reject the backtest's Sharpe ratio of 0.62 at the 5% level: p was 0.061, just above the line. On all 16 markets over April to December 2026 it made 4.7%, a Sharpe ratio of 0.55. That is only eight and a half months, and the protocol makes the six-market test the primary one. The [original study's](carry_trend.md) verdict stays failed.

The [protocol](../../research/strengthening/CARRY_TREND_EXTENSION.md) and its three amendments were committed before any return was computed. They fix the data, the splice across the 2024 gap and the tests, and change no rule, parameter, cost or weight. The input checksums, copy checks and scoring code were committed before the single scoring run, and nothing was changed afterwards.

## Data

- **Source.** Daily closes (field `Last`, regular trading hours) of 101 futures contracts from the user's Interactive Brokers connection, copied verbatim into local files, plus Bank of England daily exchange rates. The connector gives daily history before 18 December 2025 only for CBOT, CME and Montréal contracts. So the US 2-, 5-, 10- and 20-year, SOFR and Canadian 10-year futures resume on 2 January 2025. The eight European and Japanese bond futures, Euribor and SONIA resume in 2026.
- **The gap.** Each market's IBKR prices are shifted to start at its last pinned price from 28 March 2024, so the missing nine months count as one day with no change. January to March 2025 is burn-in. The slowest trend rule still holds about 60% of its March 2024 state after that, so it is partly stale through 2025.
- **Checks.** Every file has increasing weekday dates. The protocol's spike rule flagged 2,478 bars in 91 of the 101 contracts. Most flags come from spreads between adjacent contracts whose daily change is usually near zero, so eight times the median is a tiny threshold. Every flagged contract was requested a second time, and every flagged bar matched, so no price was corrected. The 16-market run reproduces the frozen 2013–2024 Sharpe ratio of 0.62 exactly, and the frozen study's own outputs reproduce byte for byte.

| Markets | First IBKR day | Contracts held | Days without a carry price |
|---|---|---|---:|
| US 2-, 5-, 10- and 20-year, Canadian 10-year | 2 January 2025 | 9 quarterly | 0 |
| SOFR | 2 January 2025 | Dec 2027 to Sep 2029 | 0 |
| Schatz, Bobl, Bund, Buxl, OAT, BTP | 2 January 2026 | Sep 2026, Dec 2026, Mar 2027 | 47 |
| Gilt | 2 January 2026 | Sep and Dec 2026 | 62 |
| JGB | 16 March 2026 | Dec 2026 and Mar 2027 | 61 |
| Euribor | 2 January 2026 | Dec 2027 to Dec 2028 | 0 |
| SONIA | 2 January 2026 | Dec 2028 to Dec 2029 | 0 |

## Primary test: six markets, 1 April 2025 to 16 December 2026

Returns are a share of fixed capital, not compounded. The combined portfolio ran at 8.8% volatility, well below its 20% target, because trend and carry often offset each other.

| Portfolio | Return a year | Volatility | Sharpe | Max drawdown | Total | Newey–West p | Test against 0.62, p |
|---|---:|---:|---:|---:|---:|---:|---:|
| **Combined** | **−5.7%** | 8.8% | **−0.65** | 14.3% | **−10.0%** | 0.785 | **0.061** |
| Combined, double spread | −6.1% | 8.8% | −0.70 | 14.8% | −10.7% | 0.802 | 0.054 |
| Trend only | −7.2% | 19.4% | −0.37 | 29.3% | −12.5% | 0.683 | 0.101 |
| Carry only | −2.0% | 8.2% | −0.25 | 17.1% | −3.5% | 0.637 | 0.110 |
| Always long, same sizing | −13.9% | 19.8% | −0.70 | 42.3% | −24.3% | 0.845 | 0.028 |

| Test | Result | Passed |
|---|---|:---:|
| Positive with normal and double spreads | −10.0% and −10.7% | ✗ |
| Consistent with the backtest: the test that the true Sharpe ratio is below 0.62 does not reject at .05 | t −1.55, p 0.061 | ✓ |
| Significant on its own: Newey–West p below .05 | 0.785 | ✗ |
| **Verdict** | not positive, not rejected | **inconclusive** |

Alpha against always-long was −6.4% a year (p 0.82), with a beta of −0.05. Costs were 0.95% of capital, 0.41% of it in SOFR.

| Quarter | Combined | Trend | Carry | Always long |
|---|---:|---:|---:|---:|
| 2025 Q2 | −3.3% | −6.0% | −0.1% | −1.3% |
| 2025 Q3 | −1.2% | −3.5% | +1.0% | +3.6% |
| 2025 Q4 | −4.0% | −6.7% | −0.4% | −5.3% |
| 2026 Q1 | −4.5% | −8.6% | +1.9% | −4.8% |
| 2026 Q2 | +1.5% | +3.0% | −0.1% | −4.7% |
| 2026 Q3 | **+8.9%** | **+27.2%** | −11.0% | **−20.9%** |
| 2026 Q4 to 16 December | −7.3% | −17.9% | +5.2% | +9.0% |

Trend lost in every quarter from April 2025 to March 2026, then made 27% in the third quarter of 2026, when the five bond futures fell between 1% and 10% and the always-long portfolio lost 21% of capital. It gave back 18% when prices recovered. It protected the portfolio in the sell-off, as it did in 2022, but did not earn enough to cover a year of steady losses.

| Market | Combined | Trend | Carry |
|---|---:|---:|---:|
| US 2-year | +2.7% | +1.4% | +2.8% |
| US 5-year | −0.4% | −0.4% | −0.1% |
| US 10-year | −2.3% | −2.1% | −1.6% |
| US 20-year | −4.5% | −5.6% | −1.6% |
| Canadian 10-year | −4.3% | −6.4% | −0.6% |
| SOFR | −1.2% | +0.7% | −2.5% |

## Secondary test: 16 markets, 1 April to 16 December 2026

| Portfolio | Return a year | Volatility | Sharpe | Max drawdown | Total | Newey–West p | Test against 0.62, p |
|---|---:|---:|---:|---:|---:|---:|---:|
| **Combined, 16 markets** | **+6.3%** | 11.4% | **0.55** | 8.6% | **+4.7%** | 0.324 | 0.478 |
| Combined, double spread | +5.8% | 11.4% | 0.51 | 8.8% | +4.3% | 0.337 | 0.464 |
| Trend only | +11.5% | 24.6% | 0.47 | 21.0% | +8.5% | 0.352 | 0.451 |
| Carry only | −1.6% | 10.2% | −0.16 | 12.6% | −1.2% | 0.554 | 0.249 |
| Always long | −16.3% | 20.0% | −0.82 | 29.7% | −12.1% | 0.765 | 0.102 |
| Combined, six markets, same window | +4.3% | 10.5% | 0.41 | 9.5% | +3.1% | 0.373 | 0.433 |

Bobl (+3.0%) and Schatz (+1.9%) earned most; Bund (−0.9%), Canadian 10-year (−0.7%) and US 20-year (−0.6%) lost most. By the same rules this window would count as having held up, but it is 186 trading days, its Newey–West p is 0.32, and the late bond markets held contracts quoted at settlement prices with little or no trading for much of the year.

## What this does and does not show

1. **Too short to decide.** With 1.7 years of returns the standard error of a Sharpe ratio is about 0.77. The primary result, −0.65, is 1.55 Newey–West standard errors below the backtest's 0.62; the secondary, 0.55, is close to it. Neither test can confirm or reject the strategy.
2. **The primary test is on the weakest markets.** Over 2013 to March 2024 the same six markets, run alone, earned a Sharpe ratio of only 0.13 (2.5% a year, Newey–West p 0.34). European and Japanese bonds earned most of the original 0.62. The data limit, not a choice, put the primary test on these six.
3. **Stale state after the gap.** The slow trend rules resumed from March 2024 values, and trend lost in each of the first four scored quarters. This is part of the frozen design, not a reason to rescore.
4. **Price quality.** `Last` closes of deferred contracts are often settlement or theoretical prices with zero volume. This matters most for the late bond markets, which held September and December 2026 contracts from January 2026. The June 2027 US contracts, the carry contracts from late November 2026, barely traded, and the December 2026 JGB had almost no volume until about August 2026. The Gilt December 2026 contract has prices only from 31 March 2026 and the JGB only from 16 March 2026, so the JGB had two weeks of burn-in. ICE bars from 6 July 2026 are stamped at midnight or 1am UTC rather than in the session; their trading dates still fall on weekdays with no duplicates.

Two copying errors of mine were caught and fixed against the recorded responses before the checks: a dropped close in the March 2026 US 5-year file and four missing closes at the end of the March 2028 Euribor file. The December 2028 SONIA contract was first requested over the wrong period and requested again, and the December 2026 JGB file was saved again after a length mismatch; its first 179 closes matched. A final comparison showed every saved file is an exact slice of a connector response. Three files were trimmed to the 14-day window the protocol sets. Connector errors and timeouts were retried. The September and December 2027 Euribor requests failed once each on a server error and then succeeded, so they are not missing contracts under Amendment 2.

The honest reading is that the strategy has not yet shown it works on data it has not seen. It lost on the six markets that could be tested from 2025, and made a little on all 16 over 2026. Only a longer run of unseen prices can settle it.

Reproduce with `make carry-trend-ibkr` once the contract files are restored to `data/raw/carry_trend_ibkr/`. Outputs are in `outputs/carry_trend_ibkr/`; inputs are verified against `research/strengthening/carry_trend_ibkr_inputs.json`, and the copy checks are listed in `research/strengthening/carry_trend_ibkr_copy_checks.csv`.
