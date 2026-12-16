# The Policy Gap · Evidence addendum

16 December 2026 revision · Personal research. Macro information cutoff 24 November. The market snapshot has its own capture date. The [protocol](../../research/strengthening/PROTOCOL.md) documents the comparisons, including refinements prompted by observed failures. The evaluation periods have already been examined.

The monthly Bank Rate first stage is materially stronger than in the earlier quarterly specification. Longer-run output effects remain imprecise. Named futures prices now support a delayed-entry simulation across 16 meetings. The candidate's net simulated P&L was −£392.50 with the central cost assumptions. Forecast combinations improve some targets, while the development evidence favours persistence for most prospective selections.

## Daily SONIA futures

The [daily protocol](../../research/strengthening/DAILY_PROTOCOL.md) fixes the candidate rules, costs and evaluation criteria. The development selector chose **cash**. The monthly committee refits on completed outcomes and earned **£282.50** over 225 evaluation sessions. The committee lost £743.00 in development. Previously examined history makes this an exploratory comparison.

The anchor trades convergence of the implied rate toward the previous Bank Rate less 5 bp. Extrapolation takes the opposite side. Trend and reversal compare the same expiry over 5, 20 or 60 sessions. Signals use the preceding close. Each row shows one-contract historical mark P&L after fees and spreads. The standard case uses one tick plus £2 per round trip. Double and four-tick cases increase the spread. The evaluation runs from January through 20 November 2026.

| Rule | 2025 net | 2026 net | Double | Four ticks | Max drawdown | Adjusted p |
|---|---:|---:|---:|---:|---:|---:|
| Anchor | −£345.50 | £1,229.50 | £1,179.50 | £1,079.50 | £487.50 | 0.577 |
| Extrapolation | £229.50 | −£1,345.50 | −£1,395.50 | −£1,495.50 | £1,781.00 | 1.000 |
| Trend 5 | −£197.50 | £1,000.00 | £687.50 | £62.50 | £805.75 | 0.848 |
| Trend 20 | −£313.50 | −£944.50 | −£1,144.50 | −£1,544.50 | £1,681.25 | 1.000 |
| Trend 60 | −£34.50 | −£353.50 | −£453.50 | −£653.50 | £1,502.00 | 1.000 |
| Reversal 5 | −£672.50 | −£1,725.00 | −£2,037.50 | −£2,662.50 | £1,960.25 | 1.000 |
| Reversal 20 | −£63.50 | £480.50 | £280.50 | −£119.50 | £1,279.00 | 0.996 |
| Reversal 60 | −£284.50 | £121.50 | £21.50 | −£178.50 | £1,227.00 | 1.000 |
| Committee | −£743.00 | £282.50 | £95.00 | −£280.00 | £504.00 | 0.995 |
| Always Long | £90.00 | −£245.50 | −£295.50 | −£395.50 | £1,652.00 | 1.000 |
| Always Short | −£235.00 | £129.50 | £79.50 | −£20.50 | £1,604.00 | 1.000 |
| Cash | £0.00 | £0.00 | £0.00 | £0.00 | £0.00 | 1.000 |

The highest 2026 net was **anchor**. Its development result was −£345.50. Removing its best evaluation month leaves £656.50. Its pointwise 95% block interval is −£554.75 to £3,099.30. The adjusted p uses the largest standardised centred profit across competing rules in each of 4,000 paired ten-session block draws. This resamples realised strategy returns with the fitted choices held fixed. **0 rules passed** the joint cost, concentration and statistical screen. Funding, collateral and fill quality remain unmeasured. [Daily results](../../outputs/strengthening/tables/daily_metrics.csv) · [Selection dates](../../outputs/strengthening/tables/daily_selection.csv)

### Earlier market regimes

After observing the daily results, I checked the anchor against 188 monthly windows from 2009-02-02 to 2024-10-01. On this disjoint fitted-curve proxy, the rule earned −£819.81 gross and **−£2,400.31 net**, with −£3,762.81 under double spreads. Each window reprices a fixed 91-day forward starting 91 days after entry. The proxy uses a constant £25 per basis point and monthly turnover. These results challenge the stability of the 2026 gain across regimes. [Earlier OIS challenge](../../outputs/strengthening/tables/historical_ois_challenge.csv)

## Monetary policy identification

The monthly design pairs MPC announcement shocks with end-month changes in Bank Rate. It uses the ONS monthly chain-volume GVA index and CPI and unemployment series for retrospective outcomes and controls. A source month with an incomplete event record stays missing. Monthly regressions include 3, 6 or 12 lags of GVA, CPI, unemployment and Bank Rate. The matched samples use only months observed for every instrument being compared. The sign-separated UKMPD variant also controls for the corresponding information component. Outcome units are percent of level for GVA and CPI, and percentage points for unemployment, per 100 bp initial Bank Rate change.

The author workbook adds the high-frequency instrument of Cesa-Bianchi, Thwaites and Vicondoa (CTV) and their extension of the Cloyne–Hürtgen narrative instrument. These designs use different measurements and exclusion assumptions. [ONS monthly output](https://www.ons.gov.uk/economy/grossdomesticproductgdp/timeseries/ecy2/mgdp) · [BoE UKMPD](https://www.bankofengland.co.uk/working-paper/2023/measuring-monetary-policy-in-the-uk-ukmpd) · [CTV paper and data](https://ambrogiocesabianchi.com/publications.html) · [IMF monthly LP-IV application](https://www.imf.org/-/media/files/publications/selected-issues-papers/2024/english/sipea2024028.pdf)

| Sample | Instrument | Impact months | First-stage t² range over lag choices |
|---|---|---:|---:|
| Full | UKMPD Target | 339–345 | 15.23–19.09 |
| Full | UKMPD monetary | 338–344 | 13.35–16.33 |
| Pre-2020 | UKMPD Target | 264–270 | 23.99–27.59 |
| Pre-2020 | UKMPD monetary | 263–269 | 17.43–23.47 |
| CTV overlap | UKMPD Target | 205–211 | 24.13–29.01 |
| CTV overlap | UKMPD monetary | 205–211 | 15.73–22.33 |
| CTV overlap | CTV high-frequency | 205–211 | 16.23–19.15 |
| Narrative overlap | UKMPD Target | 134–140 | 26.54–36.17 |
| Narrative overlap | UKMPD monetary | 134–140 | 19.16–24.07 |
| Narrative overlap | CTV high-frequency | 134–140 | 19.36–26.21 |
| Narrative overlap | CTV narrative extension | 134–140 | 29.10–47.10 |

The full-sample 12-lag impact first stage remains above 10 when leaving out any single calendar year. The minima are 10.40 for Target and 11.34 for the information-separated instrument. Ten is a heuristic for relevance. Neither that statistic nor the fact that all 99 lead-placebo sets include zero verifies exclusion. The monthly outcome series come from revised vintages, and the UKMPD decomposition is treated as given.

The same-month response is a warning for causal interpretation. **19 of 33** output sets lie wholly above zero following a tightening. Monthly GVA includes activity before the announcement. Common news and central-bank information may also explain a positive association. A timing sensitivity measures cumulative growth from the meeting month to horizon h, removing the impact month's change. **127 of 132** such sets include zero at 12–36 months. This change of outcome also removes any genuine immediate effect. [Timing sensitivity](../../outputs/strengthening/tables/post_impact_gva.csv)

The exact inversion of the pointwise HAC Anderson–Rubin test includes zero in **131 of 132** output specifications at 12–36 months. The lone exclusion is positive. At 12 months in the full sample with 12 lags, the sets are UKMPD Target [-3.07, +5.59], UKMPD monetary [-2.63, +4.83]. These results support a more reliable first stage and give a direct measure of how much uncertainty remains about output.

![Monthly first stage and output response](monthly_identification.png)

## Forecast comparisons

Development requires both the forecast origin and publication of its outcome before 1 January 2023. The correction excludes 2,013 crossing prediction rows from both score samples. They become available for expanding-window estimation only after release. The archived ledger retains the earlier selections. The revision is a retrospective recalculation at the November data cutoff.

Each later comparison uses the same model origins and realised releases. Repeated forecasts of a GDP quarter count together, with equal weight on each unique target. Block intervals use 2,000 paired draws. The intervals are pointwise and the searches cover multiple horizons and models.

| Model | Lower target MAE vs persistence | Pointwise interval favours model | Median skill | Worst skill |
|---|---:|---:|---:|---:|
| Persistence | 0/29 | 0 | +0.0% | +0.0% |
| V2 development choice | 8/29 | 3 | +0.0% | -155.7% |
| Equal mean | 16/29 | 8 | +6.3% | -1156.9% |
| Median | 15/29 | 7 | +0.1% | -16.7% |
| Trimmed mean | 17/29 | 6 | +1.0% | -15.5% |
| Robust stack | 17/29 | 2 | +6.2% | -1123.5% |
| Guarded stack | 16/29 | 3 | +4.5% | -36.7% |

Two autoregressions made extreme 12-month GDP predictions. The guarded stack limits their contribution using dispersion among forecasts known at the origin. At 12 months, its target MAE is **0.411 percentage points**, versus **4.894** for the unguarded stack and **0.400** for persistence, over 11 unique quarters. The guard is a diagnosis and sensitivity added after observing those errors.

The prospective selection keeps persistence for 28 of 29 target and horizon pairs. It uses pre-2023 scores and published labels only. 28 forecasts have 95% residual bands. The ledger records the actual forecast generation time. Prospective skill will be measurable as targets publish.

## Exchange-traded futures

The broker export contains 2,800 daily bars across named contract expiries and 4 delayed bid/ask snapshots. 102 bars failed volume or price checks. One-contract quoted spreads are £6.25, £10.00, £12.50. The broker supplies a last-trade timestamp on some snapshots and omits an exchange timestamp for the bid and ask. Daily futures closes may reflect settlement. [ICE Long Gilt](https://www.ice.com/products/37650336/LONG-GILT-FUTURE) · [ICE Three Month SONIA](https://www.ice.com/api/productguide/spec/68361266/pdf) · [IBKR historical bar conventions](https://interactivebrokers.github.io/tws-api/historical_bars.html)

Use the first subsequent quarterly SONIA accrual period and the rate signal two sessions before each meeting. Take the following session's closing mark as entry and the meeting day's mark as exit. The signal uses a fixed 25 bp move size, −5 bp SONIA basis, 5 bp threshold and an unchanged rate through the futures accrual period after the forecast decision. That last assumption can be materially wrong. Refit the pre-2023-selected committee model at the signal date to cover all 16 meetings. The first pass using only eligible archived forecasts covered 10 meetings and is retained.

| Strategy | Active meetings | Gross mark P&L | Net with one standard tick and £2 fee |
|---|---:|---:|---:|
| Policy gap | 15 | −£175.00 | −£392.50 |
| No-change gap | 16 | −£350.00 | −£582.00 |
| Expected decision sign | 15 | −£925.00 | −£1,142.50 |
| Matched always long | 15 | −£925.00 | −£1,142.50 |
| Matched always short | 15 | £925.00 | £707.50 |
| Cash | 0 | £0.00 | £0.00 |

Removing the worst meeting changes the policy-gap net to £422.00. Removing the best changes the matched short to −£78.00. Both signs depend on individual meetings. [Meeting influence](../../outputs/strengthening/tables/event_influence.csv)

The sign of the policy-gap result is negative even before trading costs. The sample is short and the always-short comparator has directional rate exposure. This simulation uses historic daily marks and scenario costs. Executable validation requires contemporaneous side quotes at the entry and exit times, depth for the assumed size, verified fees and funding, and preferably actual execution records. Read-only market access leaves those items unverified.

The [calculation tables](../../outputs/strengthening/tables), [source hashes](../../data/metadata/strengthening/manifest.json) and [forecast ledger](../../research/strengthening/forecast_ledger.jsonl) provide the audit trail. Raw broker exports, quote details and trade-level marks stay in the private local cache. See [the contribution record](../../CONTRIBUTIONS.md).
