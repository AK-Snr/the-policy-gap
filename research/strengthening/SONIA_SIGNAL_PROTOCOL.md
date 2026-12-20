# SONIA-only forecast and execution test · 20 December 2026

Freeze before scoring. The original 21-session target and the sterling model's
annual losses are known. Earlier tests used parts of these dates and contract
histories. New price signals are not a new time holdout. Before this test we
checked source availability, field definitions and eligible broker dates. No
new model result has been observed. Preserve all earlier tests and ledgers.

## One candidate, two targets

Use Bank of England OIS, Bank Rate, nominal gilts and implied inflation, plus
US Treasury par yields. No equities, gold, other instruments' P&L, interest on
collateral, reinvestment, leverage optimisation or position sizing. All features
are as of curve day d. Apply a one-business-day publication delay and use the
next full close for entry, d+2. Actual releases and snapshots may be later.

1. Keep the original fall in the 91-to-182-day dated forward from d to d+21.
   This is strictly a prediction diagnostic. It gives no credit in the account.
2. For the economic forecast select the quarterly third Wednesday nearest to
   d+91 calendar days, ties later. Use that contract through its next quarterly
   Wednesday. Train to predict the fall between d+2 and d+23 on those same
   dates. In the separate ICE evaluation measure the rise in that same futures
   price over those 21 sessions. Dated OIS changes are approximations to futures
   changes. No credit for switching to a different price level on a roll.

Fit a dynamic regression to volatility-normalised changes. Use clipped, multi-speed
pressure from short sterling rates, 2-year gilts, 2-year Treasuries and 5-year UK
implied inflation. Include the curve, policy path and interactions with repricing.
Use a small directional prior for aligned moves. Correct it via two exponentially
weighted ridge fits with half-lives of 126 and 504 sessions, shrinking towards
the prior. Divide each observation's weight by 21 to allow for overlapping labels.
Update only when the target has matured. Cap point forecasts at half of the
estimated 21-session risk. Estimate empirical 80% ranges from prior matured
standardised errors. Report the same model without external rates and inflation,
the frozen sterling forecast, no change, and constant positions as controls.
Do not select a replacement from these controls.

## Costed replay

One ICE SO3 contract, daily long, short or flat. Open when the forecast exceeds
the double-spread round trip of 1.08 bp in absolute value. Exit on a sign change.
Reverse only if the opposite side clears costs. Roll into a new expiry only
when a fresh entry clears costs. Start and end samples flat. Use the same
execution rule for the forecast controls. Reprice within expiry at £25 per bp,
including spread and commission on each side of every trade, reversal and roll.
Round trips cost £14.50, £27 and £52 at one, two and four 0.005 ticks plus £2.
Add a further one-session execution delay as a sensitivity. No assumed option
premium, unpriced overnight carry or equity/gold exposure.

Report the 2019–24 OIS proxy separately from positive-volume broker marks in
2025 and 2026. Broker coverage for the matched contract runs through the 3 November
2026 entry. No substitution of a nearer contract for the missing March 2027.
No crossing the two broker years. The original diagnostic runs from 2019 to the
latest matured target. Report every annual result, costs, active sessions,
rolls, drawdown, best day/month removal, stressed regimes, break-even spread,
and the actual matched-horizon errors. Do not annualise on assumed margin.

## Gates

For prediction require positive squared-error skill vs unchanged and the frozen
sterling model, and one-sided Newey–West p below .05 after multiplying by four
across targets and references (42 lags). Also show ICE mark skill separately.
Require positive net and double-spread net, positive net excluding the best day
and month, and a positive edge over cash, always long, always short and the old
forecast. For each sample require the worst one-sided adjusted paired p below .05
over 5/10/20-session circular blocks (4,000 draws, factor 12 across samples and
comparisons) and deflated Sharpe probability at least .95 vs 100 trials. Keep the
20-active-session and positive double-spread gates for each known 91-day Bank
Rate regime in proxy and combined ICE separately. Reporting a failed gate is
mandatory. No retuning after results. Only future timestamps can provide fresh
confirmation. No orders or executable performance claims.
