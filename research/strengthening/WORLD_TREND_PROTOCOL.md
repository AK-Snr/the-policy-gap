# Trend in world interest rates: repair, lock, test · 23 December 2026

The [three-signal test](ECONOMIC_TREND_PROTOCOL.md) failed the deflated Sharpe hurdle (.77 against .95) and had four weaknesses. This study repairs them on countries the project has already used, locks one version, and tests it once on countries the project has never used. The hurdle stays at .95 against 10 trials. Re-tuning on the failed test until it showed .95 would only measure the tuning.

This file is committed twice before the test: first with the development plan and the full test design, then with the chosen version.

## Weaknesses and what caused them

Diagnosed on the 27 futures already scored:

| Weakness | Cause found | Repair |
|---|---|---|
| Accuracy rested on the Italian short bond | Few independent markets, several per country | One 10-year rate per country, equal risk, more countries |
| Half the profit came in 2022 | Risk ran at 17.8% in 2022 and 3.5% in 2017 against a 10% target, because bets in one direction were not limited | Set total risk from how alike the current bets are |
| The economic signal added little | It was right 48% and 47% of the time in its weakest two thirds, 52% in its strongest third | Test using it only when the change is large |
| Adjusting the bet did not help | Bets were sized one at a time | Size them together |

A longer history also matters. The hurdle depends on the number of years, and 11 years cannot confirm a Sharpe ratio below about 0.95.

## Data

Monthly 10-year government bond yields and 3-month interbank rates from the OECD (`DF_FINMARK`, `IRLT` and `IR3TIB`), and economic releases from the same OECD revisions archive as before.

- **Development countries (10), all used before:** United States, Germany, France, United Kingdom, Italy, Japan, Canada, Spain, Switzerland and Korea. Development uses January 1990 to March 2024 only.
- **Test countries (13), never used:** Australia, New Zealand, Sweden, Norway, Chile, Colombia, Czechia, Hungary, Israel, Mexico, Poland, Romania and South Africa. The rule was every country in the dataset with its own currency not pegged to the euro, both series starting by December 2006 and running to at least September 2026. Before this commit I looked only at dates, gaps and unchanged or extreme steps, never at returns or signals.
- Countries using or pegged to the euro are left out because their yields largely repeat Germany's.

**Monthly averages.** These yields are averages over the month. Changes in averages are related from one month to the next even when daily rates are random, which would create false trend profits. So a signal from month t is traded evenly through month t+1, and earns the change from the average of month t+1 to the average of month t+2. The overlapping change is never earned.

## Returns

The monthly return of a country's bond is the price change of a 10-year par bond when its yield moves from last month's to this month's, plus one twelfth of last month's yield minus the 3-month rate. Zero means rates moved exactly as priced. Roll-down is ignored. This is a hypothetical financed bond or swap position, not a traded price.

Volatility is the exponentially weighted root mean square return with a 24-month span, at least 24 months of data and a floor of 0.5 points a month.

## Candidates

**Signals**, each limited to ±2:

- **Trend:** the average, over 3, 6 and 12 months, of the past return divided by volatility × √months, each limited to ±2.
- **Carry:** yield minus the 3-month rate, divided by annual volatility and by 0.5.
- **Economic:** the earlier study's score, unchanged. **Large economic** is the same score set to zero when it is between −1 and 1.

Five signal sets, averaged with equal weights over the signals a country has: trend; trend and carry; trend and economic; trend and large economic; all three.

**Three sizing methods:**

1. **Separate:** risk proportional to the signal, as before.
2. **Risk-controlled:** the same, then all positions are scaled so expected volatility is 10% a year. Expected volatility uses the average correlation between countries over the past 60 months. When every bet points the same way, all shrink.
3. **Joint Kelly:** the Kelly solution for correlated bets, using the same correlation, then scaled to 10%.

That makes 15 candidates. A 10% target is a quarter of full Kelly for an expected Sharpe ratio of 0.4.

**Choice rule.** Split development into 1990–2006 and 2007–March 2024. Choose the candidate with the highest net Sharpe ratio in its worse half. If another candidate with fewer signals is within 0.05, take the one with fewer signals. If still level, take the simpler sizing.

Costs are charged on every change in position: 1 basis point of yield for the development countries, Australia, New Zealand, Sweden and Norway, and 3 basis points for the other nine. The stress case doubles them.

## The unseen test

The chosen version runs once on the 13 test countries, from January 1990 to the latest month. A country joins when its volatility and 12-month trend exist.

**It predicts rates** only if all of these hold, using the forecast sign and the later monthly return, with Newey–West errors at 3 months on monthly averages across countries:

- accuracy above 50% with one-sided p below .05;
- R² above zero against the market's own pricing, with Clark–West p below .05. The predicted standardised return is signal × 0.2 ÷ √12;
- accuracy above always predicting lower rates than priced;
- accuracy above 50% on the largest quarter of moves.

**It is profitable** only if all of these hold:

- net Sharpe ratio above zero and Newey–West p below .05 at 3 months;
- block bootstrap p below .05 at 3, 6 and 12 months;
- **deflated Sharpe ratio of at least .95 against 10 trials** (also reported against 100);
- positive with double costs and without its best year.

**It can be trusted** only if the old weaknesses are gone:

- accuracy stays above 50% with p below .05 when any one country is removed;
- no calendar year supplies more than a quarter of the total profit;
- profit is positive in both 1990–2006 and 2007 onwards;
- profit is positive from January 2013, the period of the failed test.

The version **passes** only if it predicts rates, is profitable and can be trusted. April 2024 onwards, which no earlier study of these signals across countries has covered, is reported separately. It is too short to test.

## Limits known in advance

- The countries are new but the years are not. World rates move together, and trend following in bonds is known to have worked from 1990 to 2012.
- Yields are official averages, not prices anyone traded, and costs are assumptions. Several of the nine smaller markets were hard to trade in their early years. A pass is evidence that rates are predictable, not proof that an account would have earned this.
- Choosing among 15 candidates on development data does not bias the test, because no test return is seen first.

Score once. No country, signal, size, cost, window or threshold changes after scoring.

## Development result and locked version

Written after development on the 10 used countries, January 1990 to March 2024, and before any return or signal of a test country was computed. Net Sharpe ratios:

| Signals | Separate | Risk-controlled | Joint Kelly |
|---|---:|---:|---:|
| Trend | 0.37 | 0.36 | 0.07 |
| Trend and carry | 0.61 | 0.62 | 0.33 |
| Trend and economic | 0.51 | 0.43 | 0.11 |
| Trend and large economic | 0.54 | 0.43 | 0.15 |
| **All three** | **0.69** | 0.60 | 0.32 |

**Locked version: all three signals, equal weights, separate sizing.** It had the highest Sharpe ratio in its worse half (0.65, against 0.53 for the next best), so the tie rules were not needed. All 15 results are in `outputs/world_trend/development.csv`.

Two of the four proposed repairs failed in development and are not used. Controlling total risk and joint Kelly sizing both lowered the Sharpe ratio, and using only large economic changes did not beat using them all. What remains of the repair is breadth: one rate per country, equal risk and a longer history.

Implementation notes, also written before scoring:

- Short gaps in a yield carry the last value forward for up to six months, so the move is earned when the next value appears. This matters for Mexico, Hungary and Chile, which have scattered missing months.
- Romania has no economic releases in the archive and uses trend and carry only. Other countries use trend and carry until their first usable edition.
- The test also reports trend alone, risk-controlled sizing and always-long for comparison. None of them can change the verdict.
