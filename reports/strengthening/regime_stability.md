# Regime stability review · 16 December 2026

**No strategy cleared the statistical and economic requirements.** All 13 active daily alternatives lost money in at least one policy regime with double spreads. The 439-session history contains only nine tightening sessions. Even trading every one leaves 11 additional active tightening observations needed to reach the minimum.

## Why the 2026 leader fell short

The convergence rule earned £1,229.50 in the 2026 evaluation after a one-tick spread and £2 round-trip fee. Its 2025 result was −£345.50. Pooling the two periods and doubling the spread produced £1,156.50 in flat periods, −£209 in easing and −£163.50 in tightening. Its 2026 adjusted p reached 0.587 across the expanded family and block lengths. The required maximum was below 0.05.

## Two new rules under the same costs

| Rule | Earlier OIS proxy | 2025 futures | 2026 futures | 2026 excluding best month |
|---|---:|---:|---:|---:|
| Policy continuation | −£3,079.76 | −£189.00 | £117.00 | −£383.00 |
| Pooled ridge | −£757.31 | £127.50 | −£545.50 | −£820.50 |

The first rule projects half of the preceding quarter’s policy movement. The second shares coefficients across regimes and shrinks them toward zero. Both rules fail in the earlier monthly study and each daily rule loses in one year. Both have a worst adjusted p of 1.000 in each sample. Choosing between them using the regime profits already observed would introduce another selection step.

The monthly comparison uses 127 common windows after warmup, drawn from the earlier 188 fitted-curve windows. It has seven easing windows, of which the new rules traded five and three respectively. Each needs at least six. The daily study uses the same 214 development and 225 evaluation sessions as the preceding study. The two markets differ in measurement and holding periods. Their P&Ls are assessed separately.

All bootstrap draws share time blocks across rules. The adjusted tests compare against cash across six monthly and fourteen daily series including benchmarks. The downside checks assess concentration and higher costs. A negative result provides insufficient evidence to allocate capital. Previously inspected samples limit prospective inference even if the screens later pass.

[Fixed rules and thresholds](../../research/strengthening/REGIME_PROTOCOL.md) · [Full statistical results](../../outputs/regimes/scores.csv) · [Regime coverage and P&L](../../outputs/regimes/regimes.csv) · [Year and regime detail](../../outputs/regimes/breakdown.csv)

Run `make regimes` after restoring the registered market inputs and rebuilding the reviewed study. All three tables reproduced byte-for-byte. The review includes no live positions.
