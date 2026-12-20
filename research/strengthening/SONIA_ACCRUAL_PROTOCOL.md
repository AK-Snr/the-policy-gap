# Predicting compounded SONIA through settlement

Secondary test after observing the negative repricing experiment. The economics
are different. Predict cash accrual itself and hold to settlement. No changes to
the repricing test. The same interest-rate history is known. Only archive
coverage, calendar and data availability were inspected for this experiment.

Use the Bank's SONIA Compounded Index (IUDZOS2) to verify daily compounding.
Start dates at or after the April 2018 reform. Confirm actual contract outcomes
against the index to within 0.01 bp. Use ACT/365, business-day fixings applied
over weekends and holidays, and round the final rate to 0.0001 percent, half up.
Do not assume historical publication of the index before it was introduced.

Information cutoff is the close of business day t. Assume Bank Rate publicly
known through that day, SONIA through t−2 business days, OIS through t−1.
Use only earlier published SONIA for the fixed component. Project the remainder
from the policy rate plus the median spread over 21 eligible fixings. Reconstruct
a staircase of expected policy changes by ridge fitting the first three monthly
OIS zero rates in overnight-equivalent units. Use day fractions after scheduled
meetings, zero prior moves with penalty 0.05, and no knowledge of unscheduled
decisions. If a decision is announced on t, use the observed step for that day.
Respect the September 2022 date change. Assume realised London holidays were
known, a limitation of historical replay.

1. Forecast the next 21 fixing sessions beginning t+1, 2019 onward. Benchmark the
   same dated OIS forward and a constant rate at the last known fixing. Evaluate
   RMSE, MAE, skill and paired 42-lag HAC p with a factor of four for two references
   and two study families. Require positive skill and both p below .05.
2. Use all eight complete broker quarters ending March 2025 to December 2026.
   Test one position per quarter 42 sessions before settlement, allowing time
   for scheduled decisions during accrual. Record the signal one session before
   entry. Long if predicted settlement price exceeds the signal mark by more than
   a double-spread round trip, short for the opposite and otherwise cash. Hold
   until settlement. Benchmark the signal and next close separately. Charge the
   full standard £14.50 round trip, stress £27 and £52 despite cash settlement.
   Show forced-direction and constant long/short diagnostics. Require positive
   skill versus the signal price, both years profitable at double cost, positive
   net without the best quarter, and positive advantage against both directions
   and cash. Eight contracts cannot meet the project-wide regime and statistical
   requirements. Do not pool this result with earlier tests or assume execution.
