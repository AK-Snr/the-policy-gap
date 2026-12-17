# Multi-market carry and trend in rates · 17 December 2026

Freeze before scoring. Earlier studies forecast one market from its own curve and failed. This study tests two documented sources of return, carry and trend, across government bond and short-rate futures in several countries, with position sizes set by volatility and a half-Kelly risk target. The rules follow published work (Moskowitz, Ooi and Pedersen 2012 on time-series momentum; Koijen, Moskowitz, Pedersen and Vrugt 2018 on carry; Carver's *Systematic Trading* and *Advanced Futures Trading Strategies* for scaling and sizing). Nothing is fitted to returns.

Before freezing I examined only file coverage: start and end dates, row counts and missing carry prices. No return, forecast or P&L was computed. The [deferred test](DEFERRED_PROTOCOL.md) already scored simple trend and carry votes on SONIA3 for 2020–2024, so that one market's result is known. I also know from public record that trend following did well in 2014 and 2022.

## Data and universe

Use the pysystemtrade repository at commit `bbf5cf823e16be1cca27493a94099eb8cf33f6e7`: back-adjusted and multiple price files, instrument and spread-cost configuration, and FX rates against the US dollar. Its prices end on 28 March 2024. Record each file's SHA-256 on first download and verify it on every run.

The universe was fixed by contract liquidity and country coverage, before any return was seen. It holds 16 markets:

- **Bonds (13):** Schatz, Bobl, Bund, Buxl, OAT, BTP, Long Gilt, JGB, Canadian 10-year, and US 2-, 5-, 10- and 20-year.
- **Short rates (3):** SOFR (spliced with Eurodollar history in the source), three-month Euribor and three-month SONIA.

Eurodollar, short sterling, Canadian bankers' acceptances and CORRA have no files at this commit.

Use the last price of each calendar date. A market trades once it has 256 daily prices.

## Forecasts

All volatility is an exponentially weighted standard deviation of daily price changes with a 35-day span.

- **Trend.** For spans of 8/32, 16/64, 32/128 and 64/256 days, take the fast minus slow exponential moving average of the adjusted price, divided by price volatility.
- **Carry.** Price minus the carry contract price, divided by the years between the two contracts. Convert to an annual Sharpe-like ratio by dividing by 16 times the daily price volatility, then smooth with a 90-day span. Carry prices missing within a day use the last valid one, for up to five days.

Each rule's scalar makes its average absolute forecast 10. It is the pooled median absolute raw forecast across markets, using data up to the end of the previous year. Before one full year exists, use the first year's value. Cap each forecast at ±20.

The combined forecast weights the four trend rules 12.5% each and carry 50%. It is multiplied by a forecast diversification multiplier of one over the square root of w′ρw. Here ρ is the pooled correlation of the rule forecasts using data to the previous year end, with negative correlations floored at zero, and the multiplier is capped at 2.5. The result is then capped at ±20. Trend-only and carry-only portfolios use the same steps with their own weights.

## Positions, Kelly target and costs

Target contracts = forecast ÷ 10 × capital × 20% × instrument weight × instrument diversification multiplier ÷ the annual cash volatility of one contract. That cash volatility is 16 × daily price volatility × point size × the exchange rate to pounds. The 20% annual risk target is half Kelly for an expected Sharpe ratio of 0.4. Full Kelly sets volatility equal to the Sharpe ratio.

Instrument weights are equal across markets that are trading. The instrument diversification multiplier is one over the square root of w′Hw. H is the correlation of weekly returns from each market's own sized position, using data to the previous year end, floored at zero and capped at 2.5. Use 1 before two years of portfolio history exist.

Positions are fractional contracts. A position trades only when it is more than 10% of its forecast-10 position away from target, and then only to the edge of that band. Positions are set at each close and earn the next day's price change. Each contract traded costs the configured spread cost times the point size, plus the configured commission per contract, or 2 units of local currency if none is configured. A roll is charged as two trades on the whole position. The stress case doubles the spread part. Returns are a percentage of fixed capital. Results do not depend on the capital level. Whole contracts are reported as a separate check at £1 million and £10 million.

## Test and requirements

The primary window is 2 January 2013 to 28 March 2024. It starts after the canonical trend paper's sample ended and covers almost all of the carry paper's publication period. Full history from 1984 is reported as a secondary result.

Report annual return, volatility, Sharpe ratio, maximum drawdown, skewness, each year, 2022, the trend and carry components, and every market's contribution. Also run the same sizing on an always-long position in every market as a benchmark. Regress strategy returns on the benchmark to separate skill (alpha) from bond exposure (beta).

The combined portfolio is **profitable** only if all of these hold over 2013–2024:

- net Sharpe ratio above zero;
- a one-sided Newey–West t-test at 10 lags with p below .05;
- circular block bootstrap p below .05 at 5, 10 and 20 day blocks;
- deflated Sharpe ratio of at least .95 against 10 trials, the three reported portfolios plus design choices;
- positive with double spreads;
- positive after removing its best calendar year.

Also report the deflated Sharpe ratio against 100 trials, the number of all trading rules recorded in the project. The result has **alpha** if the intercept of the benchmark regression is positive with one-sided Newey–West p below .05.

Score once. No universe, rule, parameter, cost, window or threshold changes after scoring.

## Implementation notes, added before scoring

Written after the code and its synthetic-data tests, and after a data check that looked only at coverage, carry levels, contract volatility and cost per contract. No return was computed.

- The forecast diversification multiplier is 1 until the pooled history holds 512 days of rule forecasts.
- Once a carry price has been missing for more than five days, the smoothed carry forecast keeps its last value until carry prices return. Daily carry is missing on 64% of 2013–2024 days for Buxl, 58% for the Canadian 10-year, 34% for OAT, 26% for Schatz and 25% for the US 5-year.
- A market also needs an exchange rate to pounds before it can trade. Euro rates start in September 1999 and yen and Canadian dollar rates in March 1991, which only affects the full-history result.
- On days a market has no price, its position is held and it does not trade.
- One-sided bootstrap p-values use 4,000 paired circular block resamples, with the project's fixed seed.
- Typical cost of one contract traded, in units of its annual volatility: 0.024 for Euribor, 0.008 for Schatz, 0.005 for SOFR and at most 0.003 for the others.
