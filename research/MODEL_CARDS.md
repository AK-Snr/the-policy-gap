# Development model cards

## Macro benchmarks
Input: headline CPI YoY and GDP QoQ, percent units. Unchanged predicts last observation; mean predicts expanding sample mean; AR(1) fits OLS with intercept on expanding lagged observations. Minimum training 40, start 1997. One observation ahead; no economic causal interpretation. Training at each historical origin uses the latest eligible archived snapshot, conservatively delayed after publication. Target is earliest archived estimate for next calendar period. No hyperparameter search, winsorisation or model selection from holdout. Pandemic observations retained. MAE/RMSE are descriptive. Forecast intervals, calibration, richer predictors, formal comparison tests and revision sensitivity remain incomplete. Current forecasts are point forecasts only.

## Normative rule
Percent-unit formula i = r* + pi + 0.5(pi − 2) + 0.5x. Real neutral rate 0/1/2 and output gap −2/0/+2 are assumed scenarios, not estimates. Current headline CPI used without inflation forecast horizon adjustment. No optimisation or welfare loss solved. Cannot compare this grid directly with future OIS intervals or call it an optimal policy path.

## Market expectations
BoE fitted SONIA zero curves; D(t)=exp(−z(t)t), annual decimal continuous rates. Interval forward f(a,b)=[z(b)b−z(a)a]/(b−a). Linear zero interpolation only inside supported maturity bounds. No bootstrapping from executable instruments. Curves can be revised. No physical measure or Bank Rate probability conversion. No matched gaps yet.

## Event associations
Source UKMPD Target/Path/QE factors joined with gilt-yield surprises by GMT timestamp and announcement flag. Pearson correlations only. Common price inputs, full-sample factor estimation, changing instrument coverage and central-bank information effects prevent causal or historical strategy claims.

## Financial primitives
Coupon-date, regular fixed coupon schedule; semiannual nominal yield. Face 100 by default. DV01=[P(y−1bp)−P(y+1bp)]/2 positive for a long conventional bond. Convexity central second difference divided by P×(1bp)^2. Position hedge q2=−q1 DV01_1/DV01_2. Cash P&L=q(P_exit−P_entry+coupon cash per unit)−financing−total cash costs. No accrued interest, gilt calendars, instrument-level historical funding or fully validated portfolio engine.
