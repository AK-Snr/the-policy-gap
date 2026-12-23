# Economic trend, price trend and carry in untested rate markets · 23 December 2026

**The strategy failed its locked test.** It made money after costs and met the rate-prediction conditions, but the profit is not strong enough to rule out luck across the versions tried. The prediction result also depends on one market, the Italian short bond. The new economic signal did not add a significant amount.

The [protocol](../../research/strengthening/ECONOMIC_TREND_PROTOCOL.md) was committed before any return was computed, and the code before the single scoring run. Nothing was changed afterwards. Reproduce with `make economic-trend`.

## Verdict: 11 untested markets, January 2013 to March 2024

| Question | Condition | Result | Met |
|---|---|---:|---|
| Predicts rates | Accuracy above 50%, p below .05 | 53.6%, p .026 | Yes |
| | Error below market pricing, p below .05 | R² 0.6%, p .049 | Yes |
| | Accuracy above always predicting lower rates than priced | 53.6% vs 52.2% | Yes |
| | Accuracy above 50% on the largest quarter of moves | 61.5% | Yes |
| Profitable | Net Sharpe ratio above zero | 0.68 | Yes |
| | Newey–West p below .05 | .017 | Yes |
| | Bootstrap p below .05 at 5, 10 and 20 days | .017, .016, .020 | Yes |
| | **Deflated Sharpe ratio at least .95 against 10 trials** | **.77** | **No** |
| | Positive with double spreads | +76% in total | Yes |
| | Positive without its best year | +41% in total | Yes |
| **Passes** | Both | | **No** |

Clearing the deflated Sharpe condition would have needed a Sharpe ratio of about 0.95. Against 100 trials the figure is .42. Returns are a share of fixed capital, not compounded.

## Portfolios

| Portfolio | Return a year | Volatility | Sharpe | Max drawdown | Deflated Sharpe | Rate accuracy |
|---|---:|---:|---:|---:|---:|---:|
| **Three signals** | **7.2%** | 10.5% | **0.68** | 27.5% | .77 | **53.6%** |
| Trend and carry only | 6.2% | 10.6% | 0.58 | 20.8% | .65 | 51.9% |
| Trend alone | 8.6% | 11.4% | 0.75 | 19.8% | .84 | 53.7% |
| Carry alone | 0.9% | 10.3% | 0.08 | 69.1% | .10 | 52.6% |
| Economic trend alone | 4.2% | 12.4% | 0.34 | 49.2% | .34 | 49.2% |
| Fixed bets, same direction | 7.9% | 10.0% | 0.79 | 25.2% | .86 | 53.6% |
| Always long | 2.1% | 9.5% | 0.23 | 60.8% | .21 | 52.2% |

- **Alpha.** Against always-long the three-signal portfolio earned 6.6% a year of alpha (p .029).
- **Third signal.** It added 1.0% a year over trend and carry (p .35). Alone it called direction no better than chance, but was right on 60.8% of the largest quarter of moves.
- **Adjusting the bet did not help.** Fixed bets had the higher Sharpe ratio. The gap is not significant (t −0.71 at equal volatility). Strong forecasts were right 54.3% of the time and weak ones 53.2%.

## Weaknesses

These checks were made after scoring. They do not change the verdict.

- **One market carries the accuracy result.** The Italian short bond was called correctly 68.7% of the time, but always predicting lower rates than priced was right 67.9% of the time there. Without it, accuracy is 51.5% (p .18).
- **One year supplies half the profit.** 2022 made 42.4% of capital out of 83.2% in total. The strategy lost 16.1% in 2021, 4.4% in 2023 and 3.7% in early 2024. Without 2022, accuracy is 52.7% (p .048).
- **Few markets early on.** Until June 2015 only three markets were traded. Switzerland was too expensive to trade throughout, and Fed funds were traded only in 2019 and 2022–2024.
- **New countries alone** (Spain, Switzerland and Korea) had a Sharpe ratio of 0.43 (p .091) and 52.0% accuracy (p .22).
- **Not independent evidence.** These markets move with the 16 tested earlier, and the published economic-trend research covers most of these years.

## Secondary results

| Markets | Three-signal Sharpe | Deflated Sharpe | Accuracy | Gain from third signal |
|---|---:|---:|---:|---:|
| 16 earlier markets | 0.68 | .77 | 54.6% (p .028) | 1.8% a year (p .21) |
| All 27 | 0.76 | .84 | 54.1% (p .023) | 1.7% a year (p .23) |

Over the full history from 1999 the 11-market Sharpe ratio is 0.60, but Fed funds were the only market traded until mid-2010. The Fed funds file also holds repeated prices and a 0.685-point jump in early December 2000, so results that year are unreliable. Neither affects the primary window.

## Checks

- Separately written code reproduced the economic signal for all six countries, the 53.6% accuracy on 1,059 outcomes, and the profit from positions and raw prices (Sharpe 0.68).
- Removing all data after June 2019 changed no earlier forecast.
- A second run reproduced every output file byte for byte. All 164 project tests pass.

## Reading

The direction of the evidence is encouraging: trend-based rules made money after costs on markets they had never seen. It is not proof, and the more elaborate version was no better than trend alone. Choosing trend alone or fixed bets now would be picking a winner after seeing the results. Either would need a new locked test on prices after March 2024.
