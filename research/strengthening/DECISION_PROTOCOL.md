# Forecasting decisions at eight central banks

Written 23 December 2026, before any forecast was computed or compared with a decision. Dates, gaps in the data and the size of the spreads between short rates and policy rates were checked first.

## Question

Will the bank cut, hold or raise at its next scheduled meeting? The forecast is three probabilities. It must be right often, and it must add something to what short market rates already say.

## Banks, decisions and data

- **Unseen banks (7):** United States, euro area, Canada, Australia, Sweden, Norway and Czechia. No earlier study here forecast their decisions.
- **United Kingdom:** its decisions from 2019 were scored before. It is used for training and reported on its own.
- `decision_calendar.csv` lists the decision days and the size of each change. Dates come from the banks' own lists. Canada's website refuses automated access, so its dates come from interestratedecision.com, as do Sweden's for 2012 to 2016. Every change matches the official policy-rate series, and every date since 2009 matches that second list where it has one.
- **Unscheduled moves** (19, mostly 2001, 2008 and 2020) are not forecast. They still count as the bank's latest move once known.
- **Market rates** are official or publicly released 1 and 3-month rates: US Treasury bills, Euribor, Canadian Treasury bills (weekly), Australian bank bills, Swedish Treasury bills, Norwegian 3-month deposits (no 1-month rate is available, so 3 months is used for both), Pribor, and sterling overnight swaps.
- **The euro area rate** is the refinancing rate until May 2014 and the deposit rate afterwards.

## Two forecasts for each decision

- **One week before:** issued 7 days before the announcement.
- **Four weeks before:** issued 28 days before, or 2 days after the previous announcement if that is later.

Each uses the last market rate from an earlier day, and only decisions announced before the issue day.

## Inputs

- **Market step.** The change priced by a rate of m days (30 or 91) is (rate − announced policy rate − usual gap) × m ÷ days left after the new rate applies, in units of 25 bp, limited to ±2. The usual gap is the median of (rate − average policy rate that followed over its m days) across a past window. Only days whose full m days have passed are used.
- **Own history:** direction of the bank's last decision.
- **World:** mean direction of the other banks' latest decisions in the past 100 days.
- **Economy:** the earlier first-release inflation and growth score, limited to ±2 and signed so that positive means rising. The euro area averages Germany, France, Italy and Spain.

## Model

Three-outcome logistic regression. Cuts and rises share parameters with the signs reversed, as in the UK model. Every input enters twice: signed, for direction, and in absolute size, for the chance of any move. The one-week model uses both market steps. The four-week model uses the 3-month step only, because one month does not reach the decision. The penalty is 2 × the squared coefficients.

The model is refitted on the first day of each month on all scheduled decisions announced before it. All banks train together.

## Development

Scored on scheduled decisions from 2004 to 2012 only, with training from 2001. 20 candidates:

- **Window for the usual gap:** 183 or 365 days.
- **Banks:** one set of coefficients, or shared coefficients plus a deviation for each bank with penalty 8.
- **Inputs:** market only; plus own history; plus own history and world; plus own history and economy; plus all.

The score is the log loss averaged over the two forecasts. The market-only version with the lowest score is **the market benchmark**. The model is the other version with the lowest score. If a simpler version is within .005, it is used instead: fewer inputs first, then one set of coefficients, then the shorter window.

## One test

Scheduled decisions of the 7 unseen banks from January 2013 to 23 December 2026: 787 decisions, 204 of them moves. It is run once, after the chosen version is committed. Each forecast is judged separately.

**Predicts decisions**, if all hold:

1. It is right more often than always saying hold.
2. It calls at least half of the actual moves, in the right direction.
3. Log loss is below that of the bank's own past frequencies, p below .05.

**Beats the market**, if all hold:

4. Log loss is below the market benchmark's, p below .05.
5. That is still so without the best year.
6. That is so at 4 or more of the 7 banks.

**Worth betting on**, if both hold. The bets are on paper: tickets on each outcome priced at the benchmark's probability plus 1 cent, sized at a quarter of the Kelly amount. Nobody quotes these prices.

7. Average growth is above zero, p below .05.
8. Total growth is positive without the best year.

p-values add up each calendar month, resample blocks of 3, 6 and 12 months, take the largest of the three, and double it because there are two forecasts.

Also reported and not decisive: accuracy when the market priced a move of 5 bp or more, calibration, each bank, each year, the UK, and April 2024 onwards.

## Record from now on

The locked model then issues forecasts for each bank's next decision. They are added to `decision_ledger.jsonl`, where each entry carries the hash of the one before. Only entries made exactly 7 or 28 days before count towards the live score.

## Known limits

- The author knows in general how policy rates moved after 2013. The test guards against tuning and not against that.
- Bills and interbank rates carry credit and scarcity effects that a swap would not. The benchmark is therefore weaker than a trader's screen, most of all in Sweden, Norway and Canada.
- Decisions at different banks move together, so 787 decisions hold less information than the count suggests.

## Development result and locked version

Written after development on 2004 to 2012 and before any forecast from 2013 on was computed. All 20 results are in `outputs/decisions/development.csv`.

| Version (183-day window, coefficients by bank) | Log loss, one week | Log loss, four weeks | Average |
|---|---:|---:|---:|
| Market only (the benchmark) | .573 | .644 | .609 |
| Plus own history | .538 | .577 | .558 |
| **Plus own history and world (the model)** | **.522** | **.563** | **.543** |
| Plus own history and economy | .540 | .577 | .558 |
| All | .524 | .563 | .544 |

**Locked: market steps, own history and world, with a deviation for each bank and a 183-day window.** The benchmark is the market-only version with the same settings. The economy score added nothing.

In development the model was right 77.3% of the time a week ahead and 75.8% four weeks ahead. Always saying hold was right 73.7%.

One error was found and corrected during development. The first Australian change (February 2001) was missing from the calendar, which shifted the Australian policy rate by 50 bp in every input. The comparison was rerun and chose the same version. The code now stops if the calendar and an official policy rate disagree at any date.
