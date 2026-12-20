# Scheduled MPC decision forecast · 20 December 2026

A separate follow-up after seeing the sterling results. The 91-day model missed
the OIS benchmark. This asks a different question. Can we classify a scheduled
decision as a cut, hold or rise? No second trading strategy or changes to earlier
tests. This is a retrospective test in familiar regimes.

Use the Bank of England [vote workbook](https://www.bankofengland.co.uk/monetary-policy),
[SONIA](https://www.bankofengland.co.uk/markets/sonia-benchmark), daily Bank Rate,
the daily OIS curve and the [calendar](https://www.bankofengland.co.uk/monetary-policy/upcoming-mpc-dates).
Score all 64 scheduled announcements in 2019–26 once at each of two leads. The
primary forecast is seven calendar days before announcement, after the London close.
The early forecast is after the first business day following the prior scheduled
announcement, using the prior announcement day's curve. Use only curves strictly
before the issue date and fixings at least two London business days old. The
[September 2022 postponement](https://www.bankofengland.co.uk/news/2022/september/mpc-announcement-postponed)
is known only from 9 September. Use the original 15 September date for the early
forecast. Calendar changes apart from this are assumed known. The two emergency
March 2020 actions are outside the scheduled target. Count the 26 March decision
against the actual rate immediately before it, keeping the early forecast intact.

Extract the implied change by subtracting today's Bank Rate plus the median spread
of the latest 21 eligible SONIA fixings from the short OIS zero rate converted to
overnight units. Apportion the change over the post-meeting part of the interval
from curve date through 21 days after announcement, at least one month in total.
A simple benchmark converts the change into a probability of one 25 bp step, capped
at one, mixed with 6% uniform mass. It approximates pricing, without stripping risk
premia. A second benchmark uses expanding class frequencies with add-one smoothing.
Also report the accuracy of always predicting a hold.

Estimate deviations from the OIS benchmark with a symmetric multinomial logistic
model, penalised toward no adjustment (L2 precision 4). Include move propensity,
size and sign of the priced change, dissent from the last vote and the last decision.
Fit separately by horizon using completed scheduled meetings from 2017 only, always
before the target meeting. Freeze code before computing scores. Report multiclass
Brier loss (sum over three states), log loss, accuracy, confusion matrices and
accuracy conditional on a change. Test paired Brier gain with circular four-meeting
blocks and 10,000 centred draws, Bonferroni across two leads and two comparators.
A horizon passes only if both adjusted p-values are below .05 and Brier loss improves
against both benchmarks. Record subsequent estimates with a real timestamp. A
late capture is a monitoring observation, never a backdated test. No orders.
