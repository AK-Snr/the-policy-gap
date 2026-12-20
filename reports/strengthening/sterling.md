# Can we forecast the Bank of England and earn a return?

**20 December 2026 · [Interactive results](sterling.html)**

The strongest forecast was the direction of scheduled Monetary Policy Committee
decisions. The model called 58 of 64 correctly. A simple market estimate called
57. The diversified simulation made money, mostly from equities and gold.
**The evidence supports using the forecasts for research. It does not establish
a repeatable trading advantage.** No orders were submitted.

## What the model currently expects

The [Bank of England's 17 December minutes](https://www.bankofengland.co.uk/monetary-policy-summary-and-minutes/2026/december-2026)
report a 5–4 vote to hold at 4%. The latest available curve in this run was dated
17 December. The [monitoring forecast](../../research/strengthening/mpc_ledger.jsonl)
recorded on 20 December assigns **72.4% to a rise, 26.2% to a hold and 1.4% to a cut**
on 4 February 2027. The OIS proxy assigns 78.2% to a rise. These are estimates
from the early model, logged later than its historical cutoff. The one-week forecast
falls due on 28 January. In the most recent historical test, the model assigned
78.1% to a December rise a week ahead and the committee held.

The [separate 91-day forecast](../../outputs/sterling/snapshot.json) is 4.21% on
18 March 2027. This is a conditional mean, so it can sit between typical policy
increments. Its empirical 80% range is 4.04% to 4.34%. Actual coverage in the
historical replay was only 75.3%, and discrete decisions can fall outside this range.
The 21-session SONIA estimate is 4.381% against a starting dated forward of 4.373%.
That target failed its test.

## Scheduled decisions

Use the [official voting history](https://www.bankofengland.co.uk/monetary-policy),
[SONIA fixings](https://www.bankofengland.co.uk/markets/sonia-benchmark) and
[OIS zero curves](https://www.bankofengland.co.uk/statistics/yield-curves). Estimate
the overnight rate after each announcement by accounting for the days before
the meeting and the observed SONIA spread to Bank Rate. Recalibrate market
probabilities using only earlier scheduled decisions, previous dissent and the
last change. The 25 bp market proxy is a model of prices, not an exchange quote
of real-world probabilities.

| Forecast across 2019–26 | Correct | Correct given a move | Brier loss ↓ | Log loss ↓ |
|---|---:|---:|---:|---:|
| One week before | 58/64 | 18/21 | 0.1121 | 0.1940 |
| One-week OIS proxy | 57/64 | 18/21 | 0.1101 | 0.1977 |
| After previous meeting | 58/64 | 19/21 | 0.1555 | 0.2738 |
| Early OIS proxy | 57/64 | 20/21 | 0.1621 | 0.2919 |
| Always hold | 43/64 | 0/21 | 0.6563 | Undefined on moves |

The one-week model got 5 of 6 cuts, 40 of 43 holds and 13 of 15 rises right.
It beat historical frequencies on Brier loss (adjusted p = 0.0032). It failed
against the OIS proxy at both leads. The early and one-week results use the
same meetings and cannot be added together. The two emergency March 2020
announcements are outside this scheduled target. Past meeting dates are
reconstructed, including the September 2022 postponement.

[Protocol](../../research/strengthening/MPC_PROTOCOL.md) ·
[All calls](../../outputs/mpc/meetings.csv) · [Probabilities and tests](../../outputs/mpc/scores.csv) ·
[Confusion matrices](../../outputs/mpc/confusion.csv)

## Rate, risk and return forecasts

Walk-forward evaluation starts 2 January 2019. Positive skill means a reduction
in mean squared error versus the named benchmark. Origins overlap, so the counts
overstate the number of independent observations.

| Target | Origins | Benchmark | Skill | Adjusted p |
|---|---:|---|---:|---:|
| 91-day Bank Rate | 1,948 | Unchanged | +76.87% | 0.081 |
| 91-day Bank Rate | 1,948 | OIS forward | −1.34% | 1.000 |
| 21-session SONIA forward | 1,992 | Unchanged | −11.95% | 1.000 |
| 21-session risk | 1,989 | Trailing 21 days | +17.72% | 0.177 |
| 21-session risk | 1,989 | Exponentially weighted risk | +7.89% | 0.150 |
| 21-session excess returns | 1,989 | Zero excess | +0.75% | 1.000 |

The 91-day Bank Rate model got 84.1% of cut, hold and rise categories right versus
85.4% for the OIS proxy using a 12.5 bp threshold. Its RMSE was 19.59 bp versus
19.46 bp for OIS and 40.72 bp for no change. The 2025–26 model RMSE improved to
12.13 bp versus 13.44 bp for OIS, but direction accuracy dropped to 68.1%. The
SONIA model missed every move beyond the 12.5 bp threshold as a three-way call.
An apparently respectable overall hit rate there mainly reflects small changes.
[Annual and pooled results](../../outputs/sterling/scores.csv)

## Where the money came from

Start with £100,000. The primary portfolio holds sterling gilts, index-linked gilts
and corporate bonds. The secondary portfolio adds world equities and physical gold,
with currency risk. Neither borrows. The rule estimates risk and return, reduces
exposure when risk rises and holds remaining capital in cash. The control removes
policy inputs while keeping the same risk controls. Both wait one common close
before filling and pay 10 bp each way, including a final exit. The simulation
covers 2,010 sessions from 3 January 2019 to 17 December 2026.

| Portfolio | End value | Annualised | Worst drawdown | End value at double costs |
|---|---:|---:|---:|---:|
| Bonds | £108,776 | 1.06% | −13.91% | £107,384 |
| Bonds without policy inputs | £100,243 | 0.03% | −20.89% | £98,978 |
| Equal-weight bonds | £90,363 | −1.26% | −37.97% | £90,107 |
| Diversified | £161,643 | 6.21% | −11.21% | £159,663 |
| Diversified without policy inputs | £153,829 | 5.55% | −14.19% | £151,897 |
| Equal-weight diversified | £145,285 | 4.79% | −23.91% | £144,732 |
| Cash proxy | £120,003 | 2.31% | | £120,003 |

Global shares contributed £28,418 and gold £29,415, together **93.8% of the
diversified net gain**. Bond holdings contributed about £506, cash interest
£4,881 and modeled costs consumed £1,577. The diversified rule lost 5.35% in
2022. It earned 16.92% in 2025 but only 1.41% through 17 December 2026, below
cash at 3.45%. The bond-only rule trailed cash by £11,227 over the full sample.

The diversified portfolio's annualised Sharpe above cash was 0.59. Its adjusted
one-sided p-values were 0.067 against cash, 0.434 against equal weights and 0.195
against the no-policy control. Deflated Sharpe probability was 0.193 versus the
required 0.95. The policy inputs helped in this simulation, with considerable
uncertainty. The decision classifier is a separate study and generated none of
this P&L. The earlier [futures test](carry_trend_ibkr.md) remains inconclusive.

[Investment protocol](../../research/strengthening/STERLING_PROTOCOL.md) ·
[Attribution](../../outputs/sterling/attribution.csv) ·
[Portfolios and years](../../outputs/sterling/portfolios.csv) ·
[Decision tests](../../outputs/sterling/verdict.csv) · [Daily balances](../../outputs/sterling/wealth.csv)

## Audit and operation

The models and test code were committed before their first scores (`a43fb88` and
`8ce45d1`). These are reconstructed historical simulations using familiar regimes
and surviving funds. Historical archives can be revised. Fund prices come from
Yahoo Finance London daily charts, with ex-date distributions from iShares. A
zero-volume SWDA outlier and incomplete closes on 18 December were excluded.
Among 3,273 common dates, the median absolute relative gaps to reinvested issuer
NAVs were 0.10–0.15%, with a 6.68% maximum for corporate bonds. These checks
cannot verify fills, taxes, cash yields, real spreads or the timing of reinvestment.

- `make sterling mpc sterling-view` replays the pinned studies and rebuilds the offline page.
  The [sterling](../../research/strengthening/sterling_inputs.json) and
  [decision](../../research/strengthening/mpc_inputs.json) source hashes require
  the original local files under `data/raw/sterling/2026-12-20/`. A later download
  may differ. Raw sources stay out of Git. The page works without the sources.
- `make sterling-daily` after 18:00 UTC captures current public data, records new
  origins, scores matured observations and refreshes the page. It uses the calendar
  through 2027. Check `outputs/sterling/monitor/` and `outputs/mpc/monitor/`.
  Only exact one-week MPC records count for that prospective test. No backfilling.
- The paper accounts enter at the first usable close after actual recording, hold
  for 21 common sessions and revert to cash if no new eligible record exists.
  Balances include a modeled exit on the latest date. The opening snapshot has no
  subsequent close. The first review needs 252 matured origins per continuous
  forecast. Prospective scores use the latest retrieved outcomes, which may revise.
- `make forecast-record forecast-verify` maintains the earlier, separate frozen
  SONIA experiment. A combined command is `make paper-daily`. All commands are
  research-only. No broker credentials or order submission are involved.

## Weekday monitoring

On the project owner's Mac the user-approved login agent `uk.thepolicygap.paper-monitor`
runs the paper update at **18:30 UTC each weekday**, 19:30 in British Summer Time.
macOS checks at the half hour. A UTC gate skips weekends, earlier times and days
already completed. It can catch up later that UTC day at login or wake and retry
failed runs at the next half hour. A missed day stays missing. Public sources can
lag or fail, especially around holidays. A successful run need not add a record.

The active installation is separate because background agents cannot read this
Desktop project on the owner's Mac. Open
`~/Library/Application Support/The Policy Gap/paper/reports/strengthening/sterling.html`
for the updating report. Its live ledgers are in the installed `research/strengthening/`,
and detailed results are under `outputs/sterling/monitor/`, `outputs/mpc/monitor/`
and `outputs/forecast_log/` there. This repository contains the starting snapshot.
Keep the installed directory authoritative for monitoring. No automatic Git sync.
The runtime uses the existing local Python interpreter and a cloned environment.
Allow roughly 35 MB per successful weekday for recorded inputs, potentially more
after retries. The agent stops updating below 1 GiB free and retains existing data.

From the project root, run `/usr/bin/python3 scripts/paper_monitor.py status`
to inspect the launch agent. See `~/Library/Logs/The Policy Gap/paper-monitor.log`
for the verification and daily capture logs. Use `/usr/bin/python3 scripts/paper_monitor.py remove`
to unschedule it without deleting evidence. The install command is
`/usr/bin/python3 scripts/paper_monitor.py install`. Review changes first. The app
pins the research source and refuses a changed model for the same sterling ledger.
Refresh the official calendar and its reviewed input record before 2028.
