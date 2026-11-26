# Research defence and learning guide

This guide explains the implemented study. It is for understanding, not scripted claims of independent authorship. See CONTRIBUTIONS.md.

## 1. The three different questions
Normative policy asks what rate follows from a stated economic objective/model. Descriptive policy asks what the MPC is likely to choose. Market pricing asks what a traded or fitted instrument implies under pricing conventions and risk compensation. None is interchangeable. A Taylor prescription above a model forecast can reflect disagreement over objectives or inputs rather than a profitable mistake.

## 2. Vintages and information sets
An observation period is not its publication time. A 2015Q1 GDP value can be published in May and revised later. Store period, release, availability, vintage and retrieval separately. A historical query must choose the most recent eligible version at its decision timestamp. Source-published archives retrieved today can themselves have corrections. Month-only vintages are conservatively delayed to the next month start; no exact time is guessed.

Worked example: an initial GDP estimate of 1 is available on 1 May and revised to 2 on 1 June. A 15 May query returns 1; a 15 June query returns 2. The first value cannot be overwritten with 2 in the earlier forecast. The SQLite row-number window and the Python as-of query independently test that rule.

## 3. Different publication families
A first/second-estimate archive can differ from a quarterly-national-account vintage. Same indicator and month do not imply identical information. Compare definitions and revision timing before calling a discrepancy an error. The timely-GDP challenger chooses the most recent available observation period across two official sources, with conservative within-period vintage ordering. All old-source variants remain visible.

## 4. Forecasts and baselines
Persistence predicts the last observation. The expanding mean predicts the training mean. AR(1) predicts a+b*y_last, estimated with an intercept using earlier observations only. A better in-sample fit can forecast worse because parameters are noisy or regimes change. Compare errors on identical target dates. Do not hide the pandemic or report only the best period.

MAE is mean absolute error. RMSE is the square root of mean squared error and penalises extreme misses more strongly. A GDP growth error is in percentage points, not a return on an investment.

## 5. Prediction bands
At an origin, collect only earlier forecast errors whose outcomes have already been published. Sort their absolute values. For desired coverage c and n errors, use rank ceil((n+1)*c). With n=24 and c=.95, rank=24, so the maximum error sets the radius. With n=4 and c=.95, rank=5 exceeds the sample; the mathematically honest bound is unbounded rather than a fabricated quantile.

Exchangeability makes usual conformal coverage statements possible; macro time series can violate it. Report realised coverage, width and interval score. A 95% band that is 70 GDP percentage points wide can cover nearly everything and still be economically useless. High coverage alone is not quality.

## 6. Probabilities and proper scoring
Three probabilities describe cuts, holds and hikes and must be nonnegative and sum to one. The multinomial model uses training-only standardisation and regularised coefficients. A zero probability for a class makes an observed event's log loss infinite; regularisation and smoothed empirical benchmarks avoid unearned certainty.

Multiclass Brier score is sum_k(p_k-indicator_k)^2. For (.2,.6,.2) and a hold, the score is .04+.16+.04=.24. Log loss is -log(probability assigned to the observed class). Lower is better. Brier and log loss can rank models differently because log loss punishes confident mistakes more heavily.

## 7. Calibration and small samples
A reliability bin compares mean predicted probability with observed frequency. A bin with two events is not a precise estimate. Wilson intervals expose this uncertainty. A current probability is conditional on model inputs, not a guaranteed meeting outcome. Later-period results after model development are not a fresh independent holdout just because a table uses a new filename.

## 8. Regimes
The study uses transparent information-date rules: inflation above target plus one point, and GDP growth below zero. The four combinations describe states; they are not hidden economic truths. Transition frequencies depend on the sample and meeting spacing. Retrospectively smoothed HMM states would leak future information if used as historical signals. Regime dummies must improve chronological forecasts before greater complexity is justified.

## 9. Normative policy
The illustrative rule is i*=r*+pi+.5(pi-2)+.5*x, in percent units. With pi=2, r*=1 and x=0, i*=3. With pi=3, the same assumptions give 4.5. The output gap is actual output relative to potential, not GDP growth. Unknown neutral rates, supply shocks, forward-looking policy and loss weights make the rule conditional. Its scenario range is not a confidence interval or a welfare optimum.

## 10. Discount factors and forwards
For continuously compounded annual decimal zero rate z(T), D(T)=exp(-z(T)*T). With a one-year rate .03 and two-year rate .04, the one-to-two-year forward is (2*.04-1*.03)/(2-1)=.05. Check D(2)=D(1)*exp(-.05). A fitted interval forward is different from an instantaneous point forward and from a physical forecast of Bank Rate. SONIA basis, liquidity and risk premia matter.

An annual quoted overnight rate r has a daily-compounding continuous proxy 365*log(1+r/365). This is not log(1+r), which treats r as an annual effective rate. Exact SONIA cash accrual also needs its calendar and fixing rules. Every conversion must declare its conventions.

## 11. Policy path simulation
Simulate policy decisions at actual confirmed meeting dates, draw move magnitudes from earlier history and update the prior rate in subsequent model evaluations. A calendar jump changes the time-weighted interval average. Holding macro inputs fixed is a conditional scenario, not a full macroeconomic forecast. Parameter block bootstrap widens uncertainty but does not certify all structural or macro risks.

## 12. Policy gaps and an investment threshold
Policy gap=descriptive minus normative. Market gap=descriptive minus market. Normative-market gap=normative minus market. Align dates, horizons and rate conventions first. A rate gap is not automatically expected bond P&L. Risk premia, carry, financing, exposures, uncertainty and executable prices are additional conditions. The decision screen may correctly abstain even when a visible gap is large.

## 13. Monetary and information shocks
A policy tightening can raise rates and lower equities. A positive central-bank information shock can raise both. Rate/equity sign restrictions separate these components only under maintained structural assumptions. The bivariate covariance is whitened and rotated; all admissible rotations matter. Both shocks can occur in one event. An opposite/same-sign split is a crude sensitivity, not proof of pure shocks.

The decomposition is retrospective causal research, not a real-time tradable feature. Full-sample factor estimation and shared underlying rate inputs must not be hidden. A range across rotations is an identification sensitivity range, not a 95% sampling interval.

## 14. Local projections and IV
A local projection estimates future cumulative change y(t+h)-y(t-1) as a function of a shock and controls. Including lagged variables does not by itself make a correlation causal. High-frequency identification needs no other relevant news in the window, valid shock separation and exclusion of alternative channels.

For a single instrument after partialling out controls, beta_IV=sum(z_res*y_res)/sum(z_res*d_res). The denominator is relevance. If it is near zero, the ratio can be enormous and unstable. The study reports robust first-stage t-squared, reduced form and weak-IV-robust Anderson–Rubin sets rather than trusting a narrow-looking conventional interval.

## 15. Weak-IV confidence sets
For each candidate beta, test whether the instrument predicts y-beta*d after controls. Invert the test. The accepted values can be wide, disjoint, empty within the searched grid or touch its boundaries. A finite grid that accepts its endpoint is not proof of a finite bound or exact infinity. Weak instruments can leave an effect unpinned even in a completed, correct implementation. Exclusion cannot be proven by a first-stage F statistic.

## 16. HAC and placebos
HAC covariance sums contemporaneous score products and lagged products with declining weights. It addresses serial dependence under asymptotic conditions, not every model misspecification. The horizon affects dependence. A lead placebo asks whether current shocks appear to explain earlier outcomes, but a failed rejection is not an exogeneity certificate. Avoid mechanically choosing a placebo outcome identical to an included lagged control.

## 17. Gilt price conventions
Clean price excludes accrued interest; dirty price is the settlement value including it. A conventional gilt normally has semiannual coupons and T+1 settlement. First stubs, holidays and ex-dividend entitlement matter. The DMO's record-date boundary is inclusive: a buyer settling on that date still receives the coupon; the first excluded day is later. Mapping that convention incorrectly can create a coupon-sized error.

The source example for a 1% gilt maturing 7 September 2017, settlement 5 January 2015 and yield .655367%, has dirty price about 101.241492 and accrued interest .331492 per £100. The independent QuantLib calculation reproduces it within the stated rounding tolerance. Reference price agreement does not prove an executable historical quote.

## 18. Coupon rights across a sale
If you own a bond across its ex-dividend boundary, you may retain the coupon even after selling before its payment date. The settlement dirty price and an earned coupon receivable must both be accounted for. Buying during an existing ex-dividend period does not earn the next coupon. Short positions owe the corresponding manufactured coupon. Count entitlement, payment and financing dates separately.

## 19. Duration, DV01 and convexity
Long conventional bond prices fall as yields rise. DV01 is the price sensitivity to one basis point; a symmetric numerical estimate is [P(y-1bp)-P(y+1bp)]/2. Source modified duration gives approximate DV01=dirty_price*duration*.0001 per £100. For two legs, q2=-q1*DV01_1/DV01_2 neutralises parallel first-order risk at the sizing date. Lagged sizing can drift at entry; report the drift. Convexity explains residual nonlinear P&L under large parallel moves, while twists expose key-rate risk.

## 20. Self-financing trade accounting
Initial cash equals minus the signed entry value of the positions. At exit, add signed dirty values, coupon cash/receivables and cash financing, then subtract funding, borrow and spread charges. The trade P&L must equal mark-to-market plus coupon terms plus cash interest minus charges. With two synthetic units bought at 100, sold at 101, coupon cash 1 per unit, financing .5 and costs .2, P&L=2*(101-100+1)-.5-.2=3.3. This is a worked example, not performance.

## 21. Carry, costs and economic interpretation
Carry and roll can generate gross gains without predictive skill. Compare matched dates and exposures against an unconditional strategy and cash. Report the opposite direction and cost sensitivities. Assumed halfspreads and repo/borrow charges are scenarios until actual evidence exists. A middle reference price is not a dealer commitment to trade. Costs can eliminate an apparent edge; negative results should remain in the paper.

## 22. Capital and risk statistics
A currency P&L is not a return without a denominator. This study uses fixed £1m committed capital for its named-gilt benchmark and reports excess P&L/capital. That differs from compounded NAV performance. Annualised Sharpe uses sqrt(12)*mean(monthly excess returns)/standard deviation under a conventional scaling assumption; it is unstable in short dependent samples. Cash has no finite Sharpe when excess variance is zero. Scenario losses have no invented probabilities.

## 23. Research governance
Keep primary and secondary experiments distinct. More data are not always more independent information: thousands of revision rows can describe one quarter. Retain failed candidates and inspect source definitions before merging. Never use revised values as if they were released earlier, invent bid/ask fills, bypass a licence or claim ownership/validation that has not occurred. Research can be complete with a no-trade finding and explicitly limited identification.

## Self-assessment
Explain why a Taylor gap need not forecast the MPC. Derive the discount/forward identity. Explain why the GDP revision source matters. Reconstruct one historical as-of information set. Compute Brier and log loss for a confident mistake. Show how a first-stage denominator near zero destabilises IV. Explain an AR set touching both grid boundaries. Distinguish a rotation envelope from a confidence band. Reconcile a coupon receivable after an ex-dividend sale. Show why neutral parallel DV01 leaves twist risk. Explain how positive gross carry can coexist with negative net results. State exactly what additional evidence would be needed before an executable-alpha claim.


## 24. Direct forecasting, shrinkage and factors
A direct-horizon regression predicts y(t+h) from the vector actually known at t. Training pairs are eligible only after their labels are published. Standardise using the training mean/scale, never the whole sample. Ridge solves beta=(X'X+n*lambda*I)^(-1)X'(y-ybar). If one centred predictor has X'X=100, X'y=50 and n*lambda=10, beta=50/110=.4545 rather than OLS .5. Elastic Net additionally soft-thresholds small coefficients. Neither guarantees better future forecasts. Principal components are fitted to the training matrix; rotating a full-sample matrix before backtesting leaks information.

## 25. Calendar horizons and ragged releases
A current-period nowcast targets an observation not yet published. A one-month horizon from November targets December, even if the latest known unemployment period is August. GDP is quarterly: current-quarter and 3/6/12-month targets do not create monthly GDP. A bridge carries each known value and its age; it does not invent a release. Seasonal naive uses the last observed same-season value. Several monthly origins can predict one GDP quarter, so45 forecast errors do not imply45 independent quarterly outcomes.

## 26. Conditional policy loss
The scenario recursion is x_next=.7*x-.2*(lagged_i-pi-r*)+d and pi_next=2+.7*(pi-2)+.15*x+s. With x=0, pi=4, r*=1, i=3 and no shock/lag, the next gap is+.4 and inflation 3.4. With output weight 1 and no policy change, one-period loss is(3.4-2)^2+.4^2=2.12. The optimiser chooses a bounded12-quarter path, with discounted inflation, output and smoothing losses. Conventional/smoothed/forward Taylor comparators update as the assumed states evolve; the forward rule uses the scenario's one-quarter prediction. Calibrated expectations are not observed future data or a solved rational-expectations equilibrium. Change weights, lag or neutral rate before interpreting the path.

## 27. Questions with numerical checks
Why can a publication-age bridge help yet fail in a new regime? What is leaked if current revised history replaces a past feature vector? Compute seasonal MASE with errors(.2,.4) and known seasonal scale.3: the answer is1. Explain why a.95 band with width 70pp may have little decision value. Derive the butterfly sizing q_i=100*w_i/DV01_i for w=(.5,-1,.5): signed sizing-date DV01 sums to zero while curvature risk remains. If net P&L before spread is-£1,000 and entry+exit spread sensitivity is£500/bp, break-even spread is-2bp; no positive spread rescues that case with other assumptions fixed. Explain why none of these calculations establishes a future profit.
