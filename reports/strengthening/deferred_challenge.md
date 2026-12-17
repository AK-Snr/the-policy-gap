# Deferred SONIA challenge · 17 December 2026

**The consensus rule failed.** It earned £7,297.50 on the public 2020–2024 history and then lost in both broker years: −£145.50 in 2025 and −£149.50 in 2026. No sample reached the significance requirement and the rule had only four active easing sessions.

The [protocol](../../research/strengthening/DEFERRED_PROTOCOL.md) was committed before the scores were generated. It fixes three direction votes and requires two of the three to agree. There was no parameter search.

| Sample | Sessions | Net | Double spread | Excluding best month | Worst adjusted p | With prior-family factor |
|---|---:|---:|---:|---:|---:|---:|
| Public 2020–2024 | 952 | £7,297.50 | £6,422.50 | £3,299.50 | 0.340 | 0.681 |
| Broker 2025 | 214 | −£145.50 | −£195.50 | −£145.50 | 1.000 | 1.000 |
| Broker 2026 | 177 | −£149.50 | −£224.50 | −£390.25 | 1.000 | 1.000 |

## Where the public gain came from

The public profit is a 2022–2023 tightening result. The rule earned £7,149 in 2022 and £1,868.75 in 2023, and lost money in 2020, 2021 and 2024. Outside tightening periods it lost £2,825.50 with double spreads. Across all samples it lost £3,304.50 in flat periods with double spreads. Holding a short contract throughout earned more than the consensus on the public history (£9,145) for the same reason: rates rose.

Every component vote also failed. Trend earned £8,439.50 on the public history and lost money with double spreads in both broker years. The policy vote lost £2,216.50 in 2026. Each vote is only a direction, so its public result mostly reflects how often it was short during 2022.

## Limits

The public series is a variable deferred maturity with no volume, and the broker experiment holds the second upcoming quarterly contract. This checks whether rules transfer across maturities. It does not replace the front-contract archive in the [regime protocol](../../research/strengthening/REGIME_PROTOCOL.md#earlier-ice-contract-replay). The adjusted p-values do not account for unrecorded research.

[Scores](../../outputs/deferred/scores.csv) · [Regime results](../../outputs/deferred/regimes.csv) · [Year detail](../../outputs/deferred/annual.csv) · [Regime and sample detail](../../outputs/deferred/breakdown.csv)

Run `make deferred` after restoring the study. The public archive is pinned to a pysystemtrade commit and checked against its SHA-256 digest. All four tables reproduced byte-for-byte on 17 December.
