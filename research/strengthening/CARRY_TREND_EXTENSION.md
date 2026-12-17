# Carry and trend on later IBKR prices · 17 December 2026

Freeze before fetching. The [carry and trend study](CARRY_TREND_PROTOCOL.md) stopped on 28 March 2024, where its price history ends. This extension scores the same frozen strategy on later prices from the user's Interactive Brokers connection. No rule, parameter, market, cost or weight changes.

## What was seen before freezing

While checking coverage I saw: daily closes of the December 2026 Bund contract from March to December 2026; monthly bars of the December 2024 and December 2025 US 10-year contracts; and monthly bars of the September 2025 Bund contract. No strategy position or return was computed from them.

## Data

- **Source.** The Interactive Brokers connector, daily bars of the representative contract for each expiry, regular trading hours, field `Last`. A request reaches back at most two years, and expired contracts are listed only for about two years after expiry. Prices from April to December 2024 are therefore unavailable.
- **Contracts.** Each market uses the symbol and exchange in pysystemtrade's IB mapping (`sysbrokers/IB/config/ib_config_futures.csv`) at the pinned commit: GBS, GBM, GBL, GBX, OAT and BTP on Eurex; R (Long Gilt) and SONIA.N on ICE Futures Europe; JGB on Osaka; CGB on Montréal; ZT, ZF, ZN and ZB on CBOT; SOFR3 on CME; and EU3 (Euribor) on Eurex.
- **Copying.** The connector returns data only into the conversation. I copy each contract's bar time stamps and closing prices verbatim into `data/raw/carry_trend_ibkr/<market>/<YYYYMM>.json`, with its contract id, exchange and request period. Each file holds the bars from 14 days before the contract is first needed to 14 days after it is last needed, or the whole response if it is shorter. SHA-256 digests of every file are recorded once all files exist and are checked on every run.
- **Trading date.** The exchange's local date twelve hours after a bar's time stamp, so an evening session opening counts towards the next trading day.
- **Exchange rates.** Bank of England daily spot rates (series XUDLERS, XUDLUSS, XUDLJYS and XUDLCDS), downloaded by script, used after the pysystemtrade rates end on 29 March 2024.
- **Copy checks, before scoring.** Every file must have increasing weekday dates. A bar is flagged if its daily change, or the daily change in its spread to an adjacent contract on the same day, exceeds eight times that series' median absolute daily change. Flagged bars are compared with a second request for that contract. Bars that match are kept; bars that do not are corrected to the second request and reported.

## Contracts and continuous prices

The roll schedule follows pysystemtrade's `rollconfig.csv` at the pinned commit. Every market uses the March, June, September and December cycle. Each contract has an approximate expiry on a fixed day of its month. A contract is held until that expiry plus the roll offset in calendar days, and carry uses the adjacent contract:

| Markets | Roll offset | Carry contract | Expiry day |
|---|---:|---|---:|
| Schatz, Bobl, Bund, Buxl, OAT, BTP | −5 | next | 6 |
| Long Gilt | −5 | next | 28 |
| JGB | −20 | next | 15 |
| Canadian 10-year | −20 | next | 20 |
| US 2-, 5-, 10- and 20-year | −25 | next | 19 |
| SOFR | −1,000 | previous | 18 |
| Euribor | −700 | previous | 15 |
| SONIA | −1,000 | previous | 9 |

Over 2019–2024 this calendar rule matches the recorded held contract on 90–98% of days for the 13 bond markets, which differ only by a few days around each roll. The recorded short-rate rolls were irregular and agree on only 16–77% of days; the extension uses the configured rule.

If IBKR has no history for a scheduled contract, the next contract in the cycle replaces it in both roles.

The back-adjusted price changes each day by the change in the contract held at the previous close, so rolls add no jump. The carry gap is the held price minus the carry price, divided by the years between them, as in the frozen study.

## The gap

The IBKR segment starts on 2 January 2025, so 28 March 2024 to 2 January 2025 has no prices. The IBKR segment is shifted so that its first price equals the last frozen price: the gap counts as one day with no price change. Positions earn nothing across it, volatility sees a zero change, and the moving averages resume from their March 2024 values. The first day after the gap is charged a roll on every open position, as the held contract changes.

The moving averages need time to forget the stale March 2024 state. **2 January to 31 March 2025 is burn-in and is not scored.** After three months the slowest trend average still holds about 60% of its pre-gap state, so the slow trend rule is partly stale through 2025. This uses no future information; it is what a trader who stopped watching for nine months would have.

## Code

`carry_trend.py` is unchanged except that its yearly scalars and diversification multipliers now extend to the last year present in the data instead of stopping in 2024. Its original outputs must reproduce byte for byte. Costs, weights and the 20% risk target are as frozen. A market with no usable IBKR data for the scoring window is reported and dropped, and the frozen equal weighting applies to the rest.

## Scoring, 1 April 2025 to 16 December 2026

Report the combined, trend-only, carry-only and always-long portfolios, the combined portfolio with double spreads, each year, each market, and the alpha regression on always-long.

About 1.7 years of returns cannot establish a Sharpe ratio of 0.62: the standard error is about 0.77. The tests therefore ask whether the edge clearly persisted or clearly broke:

- **Positive:** net return above zero, with normal and with double spreads.
- **Consistent with the backtest:** a one-sided test that the true Sharpe ratio is below 0.62, using the Newey–West standard error at 10 lags, does not reject at .05. The null mean is 0.62 times the holdout's own daily volatility, divided by √252.
- **Significant on its own:** Newey–West p below .05 against zero. This needs a Sharpe ratio above about 1.3 and is not expected.

The verdict is **held up out of sample** if it is positive and consistent, **broke down** if the consistency test rejects, and **inconclusive** otherwise. The original verdict stays failed either way, because the deflated Sharpe bar concerned 2013–2024. Score once, with no changes afterwards.

## Amendment 1, before any contract file was saved

The first requests showed that the connector gives daily bars further back than one year only for CBOT, CME and Montréal contracts. For Eurex, ICE Futures Europe and Osaka contracts, daily requests over two or five years fail on every attempt, and one-year requests start on 18 December 2025; weekly bars over two years also fail. While testing this I saw daily closes of the September 2025 US 10-year, March 2025 Canadian 10-year and September 2026 Schatz contracts, and monthly bars of the March 2025 Gilt, March 2025 JGB, March 2025 Canadian 10-year and December 2027 SOFR contracts.

By the protocol's own rule, the ten Eurex, ICE and Osaka markets have no usable data for the scoring window, so the primary test drops them:

- **Primary test, six markets.** US 2-, 5-, 10- and 20-year, SOFR and the Canadian 10-year, from 2 January 2025, burn-in to 31 March 2025, scored from 1 April 2025 to 16 December 2026. Equal weights and diversification multipliers are recomputed by the frozen code over these six markets for the whole history. The verdict rules above apply to this test.
- **Secondary test, all 16 markets.** The other ten markets resume on 2 January 2026, after a gap from 28 March 2024 handled in the same way, with burn-in to 31 March 2026. This test is scored from 1 April to 16 December 2026, about eight and a half months, and reported with the same statistics. The six-market portfolio is reported over the same window for comparison.

The late markets need contracts from their first use on or after 2 January 2026, requested over one year or six months. Nothing else changes.

## Amendment 2, before scoring

Daily requests also fail for Eurex, ICE Futures Europe and Osaka contracts that expired before about September 2026, whatever the period or bar count asked for: the March and June 2026 Schatz, the June 2026 Gilt, and the June and September 2026 JGB so far. Later contracts return daily bars from 18 December 2025 or from their listing. Since Amendment 1 I have also seen daily closes of the December 2026 Schatz, September 2026 Gilt, December 2027 Euribor and December 2026 JGB contracts, and a second copy of the September 2025 US 10-year, which matched the saved file exactly. No returns or forecasts have been computed on any IBKR data.

- **Missing contracts.** A contract whose daily request fails on two attempts has no IBKR history. The existing rule applies: the next contract in the cycle replaces it in both roles. Failed contracts are listed in `MISSING` in `carry_trend_ibkr.py`.
- **Held and carry the same.** When replacement makes the held and carry contract the same, the carry contract becomes the next contract after the held one, for markets whose carry contract is the later one. For the three short-rate markets, whose carry contract is the earlier one, the carry gap is then missing.
- **Contracts not yet listed or priced.** A day on which the held contract has no price is dropped, so a late market starts on its first priced day after 2 January 2026, and the gap from March 2024 runs to that day. A day on which the carry contract has no price has a missing carry gap; the carry forecast then keeps its last value, as in the frozen code.

In the late bond markets this means holding the September or December 2026 contract from January 2026, while its prices are settlement prices with little or no trading. The secondary test is reported with this caveat. The primary test is unaffected: CBOT, CME and Montréal contracts return daily history for the whole window.

## Amendment 3, before scoring

- **Missing contracts found.** The March and June 2026 contracts of all eight late bond markets failed on two attempts each, and so did the September 2026 JGB. They are listed in `MISSING`. Since Amendment 2 I have also seen daily closes of the March 2027 JGB contract.
- **Osaka trading dates.** IBKR stamps each Osaka daily bar at 06:30 UTC, 15:30 in Tokyo, on the trading day itself: the December 2026 and March 2027 JGB contracts' first bars fall on their listing days, 16 March and 16 June 2026. The frozen rule, the local date twelve hours after the stamp, would move every Osaka bar a day later and put Friday bars on Saturdays. For Osaka, the trading date is the Tokyo date of the stamp. The other exchanges' stamps fall early in their sessions, and the frozen rule is unchanged for them.
