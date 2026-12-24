# Repairing the three-signal model and testing it on unseen countries · 23 December 2026

**The repaired model did not reach .95. Its deflated Sharpe ratio was .86 on 13 countries the project had never used.** It made money after costs and called direction 54.2% of the time, but always predicting lower rates than priced was right 55.2% of the time. It has lost money since April 2024.

The [protocol](../../research/strengthening/WORLD_TREND_PROTOCOL.md) fixed the repair plan, the 15 candidates, the choice rule and the full test before development. The chosen version and scoring code were committed before the single test run. Nothing was changed afterwards. Reproduce with `make world-trend`.

## Verdict: 13 unseen countries, January 1990 to November 2026

| Question | Condition | Result | Met |
|---|---|---:|---|
| Predicts rates | Accuracy above 50%, p below .05 | 54.2%, p .001 | Yes |
| | Error below market pricing, p below .05 | R² 0.5%, p .004 | Yes |
| | **Accuracy above always predicting lower rates than priced** | **54.2% vs 55.2%** | **No** |
| | Accuracy above 50% on the largest quarter of moves | 54.9% | Yes |
| Profitable | Net Sharpe ratio above zero, p below .05 | 0.45, p .017 | Yes |
| | Bootstrap p below .05 at 3, 6 and 12 months | .016, .024, .012 | Yes |
| | **Deflated Sharpe ratio at least .95 against 10 trials** | **.86** | **No** |
| | Positive with double costs, and without the best year | Yes, yes | Yes |
| Can be trusted | Accuracy holds with any one country removed | At least 53.8%, p at most .006 | Yes |
| | **No year above a quarter of the profit** | **1993: 26.9%** | **No** |
| | Profit in both halves, and since 2013 | Yes, yes | Yes |
| **Passes** | All three | | **No** |

Reaching .95 needed a Sharpe ratio of about 0.55 over these 37 years. At 0.45 it would take about 55 years of data. Against 100 trials the figure is .57.

## What the repairs did

| Weakness in the failed test | Now |
|---|---|
| One market carried the accuracy | Fixed. No single country matters |
| One year made half the profit | Better but not fixed. 1993 made 27% and 2022 made 25%. From 2013 alone, 2022 still made 86% |
| The economic signal added little | It helped in development (Sharpe 0.61 to 0.69) but called direction 49.3% of the time on the unseen countries |
| Adjusting the bet did not help | Not fixed. Risk control and joint Kelly sizing both did worse in development. The simple method was kept |

## Results by version and period

| Version | Return a year | Sharpe | Max drawdown | Deflated Sharpe |
|---|---:|---:|---:|---:|
| **Locked model** | **2.7%** | **0.45** | 19.3% | **.86** |
| Risk-controlled sizing | 5.1% | 0.42 | 31.7% | .84 |
| Trend alone | 2.1% | 0.19 | 45.6% | .35 |
| Always long | 5.1% | 0.45 | 69.3% | .87 |

| Locked model | Return a year | Sharpe | Accuracy |
|---|---:|---:|---:|
| 1990–2006 | 2.9% | 0.42 | – |
| 2007 onwards | 2.5% | 0.48 | 54.6% |
| 2013 onwards | 2.0% | 0.36 | 54.1% |
| April 2024 onwards (32 months) | −1.3% | −0.61 | 47.8% |

- **It matched, not beat, simply holding bonds** on Sharpe ratio over the full period, with a far smaller drawdown. Its alpha was 1.8% a year (p .079). Since 2007 it did better than holding bonds (0.48 against 0.22).
- **Trend alone would have been the wrong switch.** It looked best in the previous test (Sharpe 0.75) and earned 0.19 here.
- **Risk ran at 6.0% a year**, below the 10% target, because signals often offset each other.
- **Carry had the best accuracy** at 56.2%. This was seen after scoring, so it is a lead for a future test and not a finding.

## Limits

- The countries are new, but the years are not. World rates move together.
- Yields are official monthly averages and costs are assumptions, so this is evidence about predictability and not a trading record. Roll-down is ignored.
- Before 1999 only five countries are included and there are no economic releases.
- The previous test used daily futures over 11 years. Its .77 and this .86 are not on the same scale. The Sharpe ratio fell from 0.68 to 0.45, and the longer history is what raised the figure.

## Checks

- Separately written code rebuilt the returns, signals, positions, costs and statistics from the raw files. It matched the Sharpe ratio (0.445), the accuracy (54.2% of 4,450) and the deflated Sharpe ratio (.859).
- A second run reproduced every output file byte for byte. All 176 project tests pass.

## Reading

Two locked tests on different markets now agree. There is a small, real-looking link between these signals and later rates, worth a Sharpe ratio of perhaps 0.4 to 0.7 before allowing for luck, and none of it visible since April 2024. That is too weak to confirm with the history that exists. Trying more versions until one shows .95 would raise the hurdle and prove nothing.
