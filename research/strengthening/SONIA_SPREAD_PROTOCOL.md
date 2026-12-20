# Final exploratory check · adjacent SONIA expiries

After seeing the failed outright and settlement tests, ask one separate question
about relative value. Do differences between the futures spread and a fitted OIS
spread revert over five sessions? Both dates and individual price histories have
been used before. This test cannot provide independent confirmation. Do not
search over tenors, windows, thresholds or forecast signs. Stop historical model
selection after this diagnostic.

Select the first quarterly accrual start strictly after entry and the next one.
A positive unit is long the nearer ICE SO3 and short the farther SO3. One bp is
£25 for the pair. On curve date d compute the near minus far price spread less
the same dated price spread implied by the OIS curve, in bp. Observe at the close
of d+1. Forecast a change equal to the median residual over 20 preceding sessions
for the same expiries minus the current residual. Use no future prices in that
estimate. Abstain when observations are unavailable. Earliest entry is the
close of d+2. Exit after five further sessions with the same named contracts.
One pair at a time. Do not reopen on the exit date, cross a sample boundary or
trade missing or ineligible marks. Use 2025 and 2026 through 16 September as
separate samples. The latter ends at the limit of the two-expiry registry.

Require an absolute forecast over 2.16 bp, the double-spread cost on both legs.
Show all eligible signal errors versus no change, all trades with entry and exit
dates and net at £29, £54 and £104 round trips for the pair. Compare against
both constant signs at the identical trade times. Report forecast skill,
removal of the best trade and a one-sided paired loss test with 10 HAC lags
and factor six for three studies and two years. Require each year positive at
double spread and excluding its best trade, above both sign controls, positive
skill with adjusted p below .05 and at least 20 trades. No active position
without evidence, no optimisation after results.
