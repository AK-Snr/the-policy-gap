# Can a SONIA forecast beat market pricing after costs?

**20 December 2026 · No demonstrated trading advantage.** The revised forecast
lost £1,224 in the historical futures simulation. This reduced the previous
model's loss by £1,473 (54.6%) under identical trading rules. The new signal
lost £1,050 even before trading costs. Lower fees alone would not have made
the forecast profitable.

## One contract, with no income from other assets

The table uses saved positive-volume ICE SO3 closing marks from Interactive
Brokers. It excludes equities, gold, collateral interest and reinvestment.
Each year starts and ends flat. All figures are hypothetical sterling P&L.
The final available matched entry was 3 November 2026, with exit on 4 November.
The next required contract, for March 2027, was missing from the archive.

| Account | 2025 | 2026 through 4 Nov | Combined |
|---|---:|---:|---:|
| Revised forecast before costs | −£1,475 | +£425 | −£1,050 |
| Revised forecast after costs | −£1,562 | +£338 | **−£1,224** |
| Revised forecast at double spreads | −£1,637 | +£263 | −£1,374 |
| Previous forecast after costs | −£1,491 | −£1,206 | −£2,697 |
| Always short after costs | +£65 | +£704.50 | +£769.50 |
| Flat | £0 | £0 | £0 |

The 2026 gain reverses to a £647.50 loss without its best month. A further
session of execution delay leaves a combined loss of £1,299. The always-short
comparison is a control. The broker sample has no tightening sessions.
See the [account comparisons](../../outputs/sonia_signal/summary.csv),
[regimes](../../outputs/sonia_signal/regimes.csv) and [test decisions](../../outputs/sonia_signal/verdict.csv).

The earlier 2019–24 simulation uses fitted overnight index swap (OIS) prices.
It earned £3,787.86 after assumed costs, of which £3,644.43 came from 2022.
Always short earned £5,445.84 on those same prices. Fitted forwards cannot
establish execution profits. The [annual results](../../outputs/sonia_signal/annual.csv)
keep them separate from exchange contracts.

## What changed in the forecast

The model uses the Bank Rate path, sterling OIS, two-year gilt and US Treasury
yields, and five-year UK implied inflation. Two regressions update at different
speeds, using only outcomes that have matured. The trading forecast follows
the same quarterly contract over 21 sessions from a delayed entry. The older
91–182 day target is scored separately. The study assumes publication one
business day after the curve date and entry at the following close.

| Forecast target | Observations | Model RMSE | Market benchmark RMSE |
|---|---:|---:|---:|
| Original dated forward change | 1,992 | 22.97 bp | 21.23 bp |
| Matched quarterly forward change | 1,990 | 23.18 bp | 21.69 bp |
| Matched ICE futures change | 425 | 18.09 bp | 17.81 bp |
| Compounded SONIA over the next 21 fixing sessions | 1,991 | 4.836 bp | 4.830 bp |

Lower root mean squared error (RMSE) is better. The first three benchmarks
predict no price change. The last uses the same dated OIS forward. The
accrual forecast incorporates scheduled policy meetings and known fixings.
It reduced squared error by 84.4% against repeating the last fixing (adjusted
p = 0.0025), but the OIS benchmark was slightly more accurate. See the
[repricing](../../outputs/sonia_signal/forecast.csv) and
[accrual](../../outputs/sonia_accrual/forecast.csv) scores.

Two further tests used overlapping histories. Their results cannot be added
to the main account. Holding to settlement triggered two trades in eight
quarters and [lost £90](../../outputs/sonia_accrual/expiries.csv), or £115
at double spreads. Trading adjacent quarterly contracts against each other
generated [11 pairs](../../outputs/sonia_spread/summary.csv) and lost £519,
or £794 at double spreads. All three tests failed. Their rules were committed
before each run, but these market periods had been examined previously.

## Costs, inputs and replication

The [ICE specification](https://www.ice.com/products/68361266/Three-Month-Sonia-Index-Futures)
implies £25 per basis point. The simulation assumes a 0.005 price spread and
£2 round-trip fees per contract, charging entry, exit, reversals and rolls.
A round trip costs £14.50, £27 at double spreads and £52 at four times the
spread. Actual contemporaneous bids, offers, slippage and fills remain unknown.

Inputs include [Bank of England yield curves](https://www.bankofengland.co.uk/statistics/yield-curves),
[US Treasury archives](https://home.treasury.gov/resource-center/data-chart-center/interest-rates/daily-treasury-rate-archives)
and the [Bank's SONIA Compounded Index](https://www.bankofengland.co.uk/markets/sonia-benchmark/).
The index independently checks daily compounding to 0.01 bp. Public histories
may include revisions. Source fingerprints are in the [rates manifest](../../research/strengthening/sonia_signal_inputs.json)
and [accrual manifest](../../research/strengthening/sonia_accrual_inputs.json).
Run `make sonia-test sonia-accrual sonia-spread` with the pinned local archives.
The [repricing](../../research/strengthening/SONIA_SIGNAL_PROTOCOL.md),
[settlement](../../research/strengthening/SONIA_ACCRUAL_PROTOCOL.md) and
[spread](../../research/strengthening/SONIA_SPREAD_PROTOCOL.md) protocols define the checks.

## Forward evidence

The [launch snapshot](sonia_monitor.md) records a forecast of a 0.15 bp fall
for the quarter starting 17 March 2027. Its 80% empirical range spans a 16.07 bp
rise to a 16.38 bp fall. The initial signal was below the 1.08 bp entry hurdle.
No prospective forecast has matured at launch.

The Mac agent checks each weekday at 18:30 UTC while logged in. The installed
copy under `~/Library/Application Support/The Policy Gap/paper/` owns the live
report at `reports/strengthening/sonia_monitor.md`. Run `make sonia-verify`
there to check the ledger and seed, or `make sonia-record` for a rates-only
update. The public paper account uses fitted OIS changes. It never sends orders.
Review forecast skill after 252 matured forecasts per target.

The [Bank's holiday notice](https://www.bankofengland.co.uk/statistics/yield-curves)
says publication resumes 4 January 2027 with intervening data and a change
of data providers. Check continuity then. Historical observations can score
existing predictions. No missed predictions will be reconstructed.
