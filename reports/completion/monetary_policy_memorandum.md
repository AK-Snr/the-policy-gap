# Monetary policy memorandum

## Economic conditions and uncertainty

The latest available headline inflation is3.6% YoY, core2.8% and services3.7%; regular-pay three-month annual growth is3.5%, unemployment4.6% for its source observation period and GDP growth0.7% QoQ. These releases refer to different periods and are not simultaneous measurements of one state. Sticky services/pay pressures support an inflation-persistence scenario, while labour/revision uncertainty leaves room for weaker demand. Current Bank Rate and source dates are shown in the calculation tables.

## Policy alternatives

Normative policy follows i* = r* + inflation + 0.5(inflation minus 2) + 0.5(output gap). Neutral real rates 0/1/2% and output gaps -2/0/+2% are explicit scenarios, not observed facts or welfare-optimal estimates. GDP growth is never used as an output gap. The normative range is an assumption range, not a confidence interval.

Descriptive paths use the confirmed official MPC calendar, including the next meeting on 2026-12-17. Sixty five-decision-block parameter resamples with 100 policy draws each produce 6,000 paths. Current macro features and the historical move-size pool remain fixed; no hard zero lower bound is imposed. The bands cover selected policy/parameter variation, not all macro, structural or generated-data uncertainty, and their physical coverage has not been independently calibrated.

Market paths are interval forwards from annual continuously compounded SONIA OIS zero rates. D(t)=exp(-z(t)t), and f(a,b)=[z(b)b-z(a)a]/(b-a). Annual quoted overnight-rate scenarios are mapped with a daily-compounding proxy 365 log(1+r/365). Both sides use the same quarter-year intervals, a source-curve-date 17:00 UTC information approximation and -10/0/+10bp basis sensitivities. Risk premia, liquidity, SONIA/Bank Rate basis and curve estimation remain distinct from physical expectations.

Policy gap is descriptive minus normative; market gap is descriptive minus OIS; normative-market gap is normative minus OIS. The decision screen tests distance beyond conditional path bands under 0/25/50/100bp premium sensitivities. It never converts that rate distance directly into a validated bond-return forecast. The present investment decision is no executable-alpha claim.

## Transmission and illustrative loss

A calibrated backward-looking IS/Phillips recursion compares 12-quarter policy losses under 216 combinations of neutral rate, output/smoothing weights, demand/supply/stress shocks, persistence and transmission lag. The bounded numerical minimiser is compared against unchanged, conventional Taylor and smoothed Taylor paths under identical assumptions. Inflation stabilisation, output stabilisation and rate changes enter an explicit discounted quadratic loss.

This is a transparent conditional scenario exercise. Its initial output gaps, transmission coefficients, shocks and welfare weights are assumed; it is not an estimated causal transmission system, a solved forward-looking New Keynesian model or a uniquely optimal Bank of England recommendation. Sensitivity to these choices is part of the result.

Four verified official 2026 summary pages also form a timestamped communication corpus with transparent inflation/growth/labour/tightening/easing/stability/uncertainty dictionaries. Counts, denominators and review excerpts remain available. This small corpus is not a full historical minutes/speech/voting database; sentiment has not been manually validated, and post-decision pages never predict their own decision.

## Expected committee behaviour

Official daily Bank Rate is cross-checked against 72 change-history entries. UKMPD announcement dates supply the historical calendar; four post-April-2026 meetings are added only after their actual BoE minutes/publication dates are verified. Training now reaches 2026-11-05; future scheduled dates have no invented outcomes.

The base ridge multinomial logit uses prior Bank Rate, inflation gap, GDP growth and CPI momentum. Expanded variants add archived core/services inflation, unemployment and regular-pay growth. Timely-GDP variants repair the available-information gap without rewriting v1. A fixed 50:50 empirical-frequency mixture and ex-ante high-inflation/negative-growth rules are explicit challengers. Standardisation and coefficients are estimated on earlier training decisions only; absent classes are regularised rather than assigned zero probability.

The pre-2023-selected current challenger is Expanded / timely GDP. Its secondary later-period Brier is 0.4936 and log loss 0.9210, compared with empirical 0.5888/1.0502. The simpler common-sample base scores 0.4696/0.8680. More features therefore do not reliably dominate the simpler model. Paired five-decision block-bootstrap intervals span no improvement, and regime dummies do not establish stable incremental value. Reliability bins include Wilson intervals to expose sparse outcomes. No exceptional-performance or independently confirmed superiority claim is warranted.