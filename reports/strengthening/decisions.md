# Forecasting decisions at eight central banks · 23 December 2026

**One model now forecasts cut, hold or rise at eight central banks. A week ahead it was right on 648 of 787 decisions (82.3%) at seven banks it had never been tested on. Always saying hold was right 74.1% of the time.** It missed one locked condition: it called 46% of the actual moves in advance, and the rule was half.

It beat the market benchmark built from public short rates. A check made after the test shows that this edge disappears where better market prices exist, so it is not evidence of a way to make money.

The [protocol](../../research/strengthening/DECISION_PROTOCOL.md) fixed the rules, the 20 candidates and the choice rule before development on 2004 to 2012. The chosen version and scoring code were committed before the single test on 2013 to 2026. Reproduce with `make decision-forecast`.

## Verdict: 787 decisions at seven unseen banks

| Question | Condition | One week before | Four weeks before |
|---|---|---:|---:|
| Predicts decisions | Right more often than always hold (74.1%) | **82.3%**, yes | **79.9%**, yes |
| | **Calls at least half of the 204 moves** | **94 (46%), no** | **77 (38%), no** |
| | Better than each bank's past frequencies | p .001, yes | p .004, yes |
| | **All three** | **No** | **No** |
| Beats the market benchmark | Lower log loss | .436 vs .470, p .002, yes | .503 vs .570, p .010, yes |
| | Still so without the best year | Yes | Yes |
| | Better at 4 or more banks | 6 of 7, yes | 7 of 7, yes |
| | **All three** | **Yes** | **Yes** |
| Worth betting on, on paper | Growth above zero after costs | p .016, yes | p .017, yes |
| | Positive without the best year | Yes | Yes |
| | **Both** | **Yes** | **Yes** |

## How far to trust it

- **When it is at least 80% sure, it is right 90% of the time.** That covers 73% of decisions a week ahead. On the rest it is right 61% of the time.
- **It never called a move in the wrong direction.** Its errors are missed moves and moves that did not come. When it calls a move a week ahead, one comes 76% of the time.
- **Since April 2024** it was right 74.7% of the time a week ahead, against 61.0% for always hold. These were harder decisions, with moves at 60 of 154.
- **Stated chances match what happened** in most ranges. Outcomes given 20% to 40% a week ahead came true 40% of the time, so it is somewhat too cautious about moves.

## By bank, one week before

| Bank | Decisions | Always hold | Market benchmark | Model | Moves called |
|---|---:|---:|---:|---:|---:|
| United Kingdom (seen before) | 127 | 81.1% | 90.6% | 89.8% | 13 of 24 |
| United States | 111 | 72.1% | 87.4% | 87.4% | 21 of 31 |
| Euro area | 120 | 76.7% | 78.3% | 85.8% | 11 of 28 |
| Canada | 112 | 74.1% | 83.0% | 84.8% | 15 of 29 |
| Sweden | 86 | 70.9% | 81.4% | 81.4% | 11 of 25 |
| Czechia | 112 | 71.4% | 75.9% | 79.5% | 14 of 32 |
| Australia | 145 | 77.9% | 80.7% | 79.3% | 14 of 32 |
| Norway | 101 | 73.3% | 78.2% | 78.2% | 8 of 27 |

## Why the market result is weaker than it looks

The benchmark uses free bill and interbank rates, which are poor measures of what traders expected. In the euro area it called only 2 of 28 moves. Overnight swap prices are better, and Australia has them for free until December 2022. This check was made after the test and decides nothing:

| Same 110 Australian decisions, one week before | Benchmark log loss | Model log loss | Model accuracy |
|---|---:|---:|---:|
| Priced from bank bills | .393 | .376 | 84.5% |
| Priced from swaps | **.261** | **.263** | **90.9%** |

With swaps the model adds nothing. The same is true a week ahead in the two banks with the cleanest prices: the United States (.274 vs .293) and the United Kingdom (.236 vs .228, p .54). So the model mostly makes up for poor price data. **Better prices would raise accuracy far more than a cleverer model.** The paper bets were placed at the weak benchmark's odds, so their growth is not available to anyone.

## Next decisions

Recorded on 23 December 2026 in `decision_ledger.jsonl`, 29 to 48 days ahead. These are practice entries: only those made exactly 28 or 7 days before a decision count.

| Bank | Decision | Cut | Hold | Rise |
|---|---|---:|---:|---:|
| Norway | 21 January | 3% | **84%** | 12% |
| United States | 27 January | 0% | 13% | **87%** |
| Canada | 27 January | 0% | **69%** | 31% |
| Sweden | 3 February | 1% | **51%** | 47% |
| Euro area | 4 February | 0% | **66%** | 34% |
| Czechia | 4 February | 2% | **77%** | 20% |
| United Kingdom | 4 February | 1% | **83%** | 16% |
| Australia | 9 February | 2% | **86%** | 12% |

## Weekday recording job

Since 23 December 2026 a job on the author's Mac downloads the public rates at 18:30 UTC each weekday and adds one forecast per bank to the log. It sends, publishes and trades nothing.

| Days that count | Banks |
|---|---|
| 24 December | Norway |
| 30 December | United States, Canada |
| 6 January | Sweden |
| 7 January | Euro area, Czechia, United Kingdom |
| 12 January | Australia |
| 14, 20, 27 and 28 January, 2 February | The same decisions again, 7 days before |

- **The Mac must be on and logged in** between 18:30 and midnight UTC. A sleeping Mac catches up if it wakes before midnight. A missed day is never filled in later.
- **A failed download** makes only that bank wait, with a new try every hour. From 22:00 UTC the last good copy is used, and the entry names the older files.
- **Some sites publish late.** On 23 December the newest Canadian and Czech rates were 7 days old and the UK ones 6. The test assumed rates from the day before, so the live score may be worse. Each new entry gives the date of its price, and a bank whose rates are over 14 days old is skipped.
- Downloads are deleted after 30 days, except on days that count.

| Command | What it does |
|---|---|
| `make decision-job-status` | Shows whether the job is on and its last finished day |
| `make decision-job-sync` | Copies the job's log into this folder |
| `make decision-job` | Installs it again, needed after a change to the code or calendar |
| `make decision-job-remove` | Stops it and keeps its log |

## Limits

- Four weeks ahead, the 3-month rate also prices later meetings, so a bank expected to move in March can look closer to moving in January.
- Decisions at different banks move together. Most of the gain came from 2022 to 2025, when rates moved often.
- The author knew in general how rates moved after 2013.
- Dates for Canada, and for Sweden from 2012 to 2016, come from a secondary list. Every change was checked against the official policy rate.

## Checks

- Separately written code rebuilt all 3,218 sets of inputs from the rate tables. A general optimiser then refitted the model for six months of the test and matched 140 forecasts to within .0000003.
- Removing all data after June 2019 left all 874 earlier forecasts unchanged.
- A second run reproduced every output file byte for byte. All 197 project tests pass.
