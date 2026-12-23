# Economic trend, price trend and carry in untested rate markets · 23 December 2026

Freeze before scoring. The [carry and trend study](CARRY_TREND_PROTOCOL.md) made money in 16 rate futures but failed the deflated Sharpe hurdle. This study adds a third signal, economic trend, and scores all three on 11 rate markets the project has never tested. It asks two questions, and both must be answered yes:

1. Does the model predict rates, meaning whether they end up lower or higher than the futures market had priced?
2. Does it make money after costs, with bets that adjust to the situation?

Nothing is fitted to returns.

## What was known before freezing

- I examined only coverage, publication lags, volatility levels, trading costs and bad prints. No return, forecast or P&L of the 11 markets was computed.
- The 11 markets move with the 16 already tested. On those, carry and trend had a Sharpe ratio of 0.62 over the same years, 2014 was the best year, and trend following is publicly known to have done well in 2022. The test is new for these markets, not independent of those results.
- Economic trend is a published idea (Brooks 2017; AQR, *Economic Trend*, 2023). AQR's sample runs to 2022, so these years are not out of sample for the idea itself.
- UK inflation, unemployment and pay made an earlier fitted UK model worse in 2012–2018. Here the direction of each effect is fixed in advance and no weight is estimated.

## Data

**Prices.** The same pysystemtrade commit, `bbf5cf823e16be1cca27493a94099eb8cf33f6e7`, ending 28 March 2024. The markets are every government bond and short-rate future in that dataset with adjusted and multiple prices, except the 16 already used, smaller or duplicate listings of those (mini JGBs, ICE Euribor), credit indices, and two short-rate contracts with little history (BSBY, SARON):

| Market | Country data | First price |
|---|---|---|
| Spanish 10-year (BONO) | Spain | March 2016 |
| Italian short bond (BTP3) | Italy | September 2011 |
| Canadian 2-year and 5-year (CAD2, CAD5) | Canada | June 2021, June 2009 |
| Swiss 10-year (CH10) | Switzerland | December 2001 |
| US 30-day Fed funds (FED) | United States | March 1990 |
| Korean 3-year and 10-year (KR3, KR10) | Korea | March 2014 |
| US 3-year, Ultra 10-year, Ultra bond (US3, US10U, US30) | United States | August 2020, March 2016, March 2010 |

Weekend prices are dropped. A market needs 256 prices before it has a forecast.

**Economy.** The OECD Original Release Data and Revisions archive (`DSD_STES_REVISIONS`, version 4.0): consumer prices, unemployment rate and industrial production excluding construction, from January 1993. It has monthly editions from February 1999, each holding the figures as they stood then. Edition M is used only from the first weekday of month M+1. Swiss unemployment and production are quarterly.

SHA-256 digests of all inputs are recorded with this protocol. Raw files stay local.

## Three signals

Price trend and carry follow the earlier protocol: four moving-average rules (8/32 to 64/256 days) divided by price volatility, and the annual roll divided by annual volatility, smoothed over 90 days. Volatility is the 35-day exponentially weighted standard deviation. For short-rate contracts it has a floor of 0.01 points (1 bp) a day, twice the usual tick, because near-zero rates otherwise turn rounding into signal.

**Economic trend** uses, for each country and edition:

- **Inflation:** consumer price inflation over 12 months, minus the same figure 12 months earlier.
- **Growth:** the average of two measures. One is 12-month growth in industrial production, averaged over three months, minus the same figure 12 months earlier. The other is the three-month average unemployment rate 12 months earlier, minus the latest. Quarterly series use the latest quarter and the quarter four earlier.
- Each measure is divided by its root mean square over the last 120 months (40 quarters) in the same edition, needing at least 36 months (12 quarters), and capped at ±3. A measure is dropped if its latest observation ended more than 184 days before the end of the edition month, or 275 days for quarterly series.
- The signal is minus the average of inflation and growth. Rising inflation or growth points to higher rates and lower futures prices. If one theme is missing, the other is used.

**Combining.** Each rule is scaled so its average absolute forecast is 10, using the pooled median from earlier years, and capped at ±20. The weights are one third each for trend (one twelfth per rule), carry and economic trend. The diversification multiplier is as before: correlations from earlier years only, floored at zero, capped at 2.5. The final forecast is capped at ±20. A positive forecast says rates will come in lower than priced. All three signals must exist.

## Bets that adjust to the situation

- **Size.** Position = forecast ÷ 10 × 10% × market weight × diversification multiplier ÷ the contract's annual cash volatility. The bet grows when the signals agree and are strong. It shrinks when they conflict, weaken or volatility rises.
- **Kelly.** A 10% annual risk target is a quarter of full Kelly for an expected Sharpe ratio of 0.4. The earlier study used 20% and had a 47% drawdown.
- **Costs.** Same costs as before: configured spread and commission per trade, two trades per roll. The stress case doubles the spread.
- **Too expensive to trade.** Each year a market is traded only if one trade costs at most 0.01 of annual volatility, measured on its last price of the previous year, or on the day it first has a forecast. This is Carver's published limit. It rules out Switzerland throughout and Fed funds in low-rate years. Their rates are still forecast and scored.
- **Delay.** Forecasts and volatility known at one close are traded at the next close. The earlier study traded at the same close.
- Weights are equal across the markets being traded. The buffer is 10%, as before. Returns are on fixed capital.

For comparison, run the same markets and rules with: trend and carry only (half each), each signal alone, always long, and **fixed bets** (the three-signal direction at a constant forecast of 10). Fixed bets show whether adjusting the size helps.

## Rate-prediction test

At the last session of each month, take the forecast for each market with one, tradable or not. The outcome is the futures price change from the next session's close to the close of the first session after the following month end. Months do not overlap. Zero change is what the market had priced. A price rise means rates came in lower than priced. An outcome needs at least 10 sessions.

- **Accuracy rate:** the share of non-zero outcomes with the predicted direction.
- **Error:** out-of-sample R² against the market's own pricing, on outcomes divided by forecast-date volatility × √sessions. The predicted value is forecast ÷ 10 × 0.2 × √(sessions ÷ 252), assuming a Sharpe ratio of 0.2 for one market.
- Tests use the monthly average across markets, with Newey–West errors at 3 lags.

The model **predicts rates** only if all of these hold:

- accuracy above 50%, one-sided p below .05;
- R² above zero, with Clark–West p below .05;
- accuracy above always predicting lower rates than priced;
- accuracy above 50% on the largest quarter of moves, where the UK model failed.

Also report accuracy by signal, market and year, and for strong (10 or more) against weak forecasts.

## Profit test

The primary window is 2 January 2013 to 28 March 2024, the same as the earlier study. The three-signal portfolio on the 11 markets is **profitable** only if all of these hold:

- net Sharpe ratio above zero;
- one-sided Newey–West p below .05 at 10 lags;
- block bootstrap p below .05 at 5, 10 and 20 days;
- deflated Sharpe ratio of at least .95 against 10 trials (also reported against 100);
- positive with double spreads;
- positive without its best calendar year.

It has **alpha** if the intercept against always-long is positive with p below .05. The third signal **adds value** if three signals beat trend and carry with a one-sided Newey–West p below .05 on the daily difference.

The strategy **passes** only if it predicts rates and is profitable.

**Power.** With 11 years, a true Sharpe ratio of about 0.74 is needed for an 80% chance of a significant result, and an accuracy rate of roughly 56%. A failure would not prove the idea wrong, and a pass would still need confirming on later data.

## Secondary results, not used in the verdict

- The new countries only: Spain, Switzerland and Korea.
- The 16 earlier markets with the same rules. Their carry and trend results are already known, but economic trend is new to them. Germany stands in for the euro area for German bonds and Euribor.
- All 27 markets.
- Full history of the 11 markets.

Score once. No market, signal, weight, cost, window or threshold changes after scoring.

## Implementation notes, added before scoring

Written after the code and its synthetic-data tests, and after a check of real inputs that looked only at signal dates and trading costs. No return was computed.

- The Ultra 10-year has no carry price until late 2018, so its forecasts start in December 2018.
- Under the cost limit, Switzerland is never traded, Fed funds are traded only in 2019 and 2022–2024, and the Spanish 10-year is not traded in 2019. From 2013 until the Korean markets start in June 2015, the portfolio holds only the Italian short bond, the Canadian 5-year and the US Ultra bond.
- Every comparison portfolio trades a market only on days when the three-signal forecast exists.
- The prediction test includes outcomes whose entry price falls on or after 2 January 2013. The last outcome ends in March 2024.
- Scalars and diversification multipliers are estimated from the markets in the set being tested.
