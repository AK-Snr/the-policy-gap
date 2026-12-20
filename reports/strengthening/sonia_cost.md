# SONIA forecasting with fewer trades

The simpler weekly strategy earned £2,219.50 after modeled costs across the
previously studied 2025 and 2026 ICE closing marks, compared with a loss of
£1,224 for the revised daily benchmark. It lost £285 in 2025. In the newly
recovered exchange settlement window it earned exactly the same as holding
the March 2027 contract long. The forecast has yet to demonstrate a reliable
market advantage.

| Sample | Simpler weekly | At double spreads | Revised daily |
|---|---:|---:|---:|
| 2025 broker marks | −£285 | −£347.50 | −£1,562 |
| 2026 broker marks through 4 November | +£2,504.50 | +£2,454.50 | +£338 |
| 9 November to 18 December 2026 ICE settlements | +£235.50 | +£223 | +£235.50 |
| 2019–24 fitted OIS prices | −£4,135.45 | −£4,347.95 | +£3,787.86 |

All amounts are hypothetical and per contract, with no equity or gold
exposure or collateral income. Each segment starts and ends flat.

## Forecast and costs

The model regresses 21-session repricing on the gap to flat Bank Rate and
five-session same-contract repricing, using a fixed shrinkage penalty and only
matured data. It recorded 17.53 bp RMSE on the broker marks versus 17.81 bp
for no change (adjusted p = .372). The earlier OIS comparison was 22.07 bp
versus 21.69 bp. The settlement extension supplied only nine overlapping
21-session outcomes. RMSE was 13.55 bp versus 15.39 bp for no change.

On the broker history the weekly candidate used 18 contract sides and paid
£130.50 in modeled costs, down from 24 sides and £174 for the revised daily
benchmark. The same simple forecast traded 18 sides on daily review too.
Weekly review alone reduced the old forecast's costs to £145 while worsening
its combined P&L to −£1,370. The base case charges £12.50 spread and £2 fees
per round trip. Settlement prices have no executable bid or ask.

[Forecast results](../../outputs/sonia_cost/forecast.csv) ·
[Account results](../../outputs/sonia_cost/summary.csv) ·
[Settlement replay](../../outputs/sonia_cost/settlement_summary.csv) ·
[Predeclared protocol](../../research/strengthening/SONIA_COST_PROTOCOL.md)

## New exchange data and forward test

The public [ICE Clear Europe archive](https://www.ice.com/clear-europe/risk-management)
supplied 30 final daily arrays for the extension. Type 60 contains the settlement
input and the contract section specifies its price scale.
[ICE array file documentation](https://www.ice.com/publicdocs/clear_europe/circulars/C09064_att1.pdf)

Across 37 contract/date comparisons on 19 overlapping November sessions,
36 broker closing marks matched the clearing prices and one differed by
0.5 bp. The extension uses only the clearing settlement convention. The
2022 and 2024 windows remain incomplete due to ICE's download limit.
The [manifest](../../research/strengthening/sonia_clearing.sha256) pins the
complete window. Raw ZIPs stay local. The longer windows are evaluated only
when each has complete coverage.

The weekday [paper monitor](sonia_monitor.md) timestamps the simpler forecast
and scores it against observed exact-contract ICE settlements after 21 sessions.
The first forecast was recorded on 20 December. No forward outcome has matured.

Run `make sonia-cost sonia-settlements` with the pinned inputs. Run
`.venv/bin/python scripts/fetch_sonia_settlements.py settle26` to restore the
extension archive. The same script can collect `settle22` and `settle24`
and register each complete window with `--pin`.
