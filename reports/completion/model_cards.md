# Model cards — version 2

All cards: personal educational use; internal computational review. 2023+ comparisons are secondary after v1 scores were seen. No independent reviewer approval or live-trading authorisation is implied. All models fail closed on invalid sources or probability/accounting invariants.

## Macro: unchanged

Purpose/targets: nowcast/forecast headline, core and services inflation, regular pay, GDP and unemployment. Inputs and estimator: Last eligible observation; no estimated parameters. Training: expanding eligible origin vectors, minimum 36 published labels. Origins 2018-11-30–2026-10-31; development before 2023, secondary later evaluation. Current candidate selection: pre-2023 MAE by target/horizon. Benchmark: unchanged on matched origins.

series,n,unique_target_periods,mae,rmse
core,46,46,0.258695652173913,0.3510852739224723
cpi,46,46,0.358695652173913,0.5403300118808232
gdp,45,15,0.32666666666666666,0.4085203653294275
regular_pay,45,45,0.42000000000000015,0.51229331875835
services,46,46,0.2717391304347826,0.38813937433999585
unemployment,44,44,0.1954545454545455,0.24214946548849467

Uncertainty: prequential 24–36 eligible residuals, 80/95% bands; missing early calibration is explicit. Failure/limits: source archives are not authenticated first releases; small samples, repeated target periods, revision/staleness, changing inflation regimes and pandemic tails; no nominal-coverage guarantee. Approved use: compare conditional research forecasts, not assert exceptional skill.

## Macro: historical_mean

Purpose/targets: nowcast/forecast headline, core and services inflation, regular pay, GDP and unemployment. Inputs and estimator: Expanding mean of known contiguous history. Training: expanding eligible origin vectors, minimum 36 published labels. Origins 2018-11-30–2026-10-31; development before 2023, secondary later evaluation. Current candidate selection: pre-2023 MAE by target/horizon. Benchmark: unchanged on matched origins.

series,n,unique_target_periods,mae,rmse
core,46,46,1.6570048895051435,2.1703910534282445
cpi,46,46,1.586390593714721,2.678194503823101
gdp,45,15,0.3285517753423673,0.40590073668829385
regular_pay,45,45,2.1773802399500473,2.6124791447122933
services,46,46,1.383521642119795,1.696846536261041
unemployment,44,44,2.2259530601763156,2.2714409893036778

Uncertainty: prequential 24–36 eligible residuals, 80/95% bands; missing early calibration is explicit. Failure/limits: source archives are not authenticated first releases; small samples, repeated target periods, revision/staleness, changing inflation regimes and pandemic tails; no nominal-coverage guarantee. Approved use: compare conditional research forecasts, not assert exceptional skill.

## Macro: seasonal_naive

Purpose/targets: nowcast/forecast headline, core and services inflation, regular pay, GDP and unemployment. Inputs and estimator: Last known same calendar season, recursively for longer leads. Training: expanding eligible origin vectors, minimum 36 published labels. Origins 2018-11-30–2026-10-31; development before 2023, secondary later evaluation. Current candidate selection: pre-2023 MAE by target/horizon. Benchmark: unchanged on matched origins.

series,n,unique_target_periods,mae,rmse
core,46,46,1.1347826086956523,1.492007693184502
cpi,46,46,2.643478260869565,3.514875221979716
gdp,45,15,0.2644444444444444,0.3228346670080867
regular_pay,45,45,1.5155555555555553,1.780262152980098
services,46,46,1.191304347826087,1.4154427790870123
unemployment,44,44,0.3704545454545455,0.4335372480589707

Uncertainty: prequential 24–36 eligible residuals, 80/95% bands; missing early calibration is explicit. Failure/limits: source archives are not authenticated first releases; small samples, repeated target periods, revision/staleness, changing inflation regimes and pandemic tails; no nominal-coverage guarantee. Approved use: compare conditional research forecasts, not assert exceptional skill.

## Macro: moving_average_3

Purpose/targets: nowcast/forecast headline, core and services inflation, regular pay, GDP and unemployment. Inputs and estimator: Mean of last three known observations. Training: expanding eligible origin vectors, minimum 36 published labels. Origins 2018-11-30–2026-10-31; development before 2023, secondary later evaluation. Current candidate selection: pre-2023 MAE by target/horizon. Benchmark: unchanged on matched origins.

series,n,unique_target_periods,mae,rmse
core,46,46,0.33840579710144925,0.4559059569098585
cpi,46,46,0.5659420289855073,0.7598785817071029
gdp,45,15,0.29703703703703704,0.35118845842842455
regular_pay,45,45,0.5607407407407411,0.6507924893524288
services,46,46,0.30869565217391304,0.3884193162258943
unemployment,44,44,0.22575757575757563,0.2629475501719195

Uncertainty: prequential 24–36 eligible residuals, 80/95% bands; missing early calibration is explicit. Failure/limits: source archives are not authenticated first releases; small samples, repeated target periods, revision/staleness, changing inflation regimes and pandemic tails; no nominal-coverage guarantee. Approved use: compare conditional research forecasts, not assert exceptional skill.

## Macro: ar1

Purpose/targets: nowcast/forecast headline, core and services inflation, regular pay, GDP and unemployment. Inputs and estimator: OLS intercept and one lag; recursively forecast without full-sample scaling. Training: expanding eligible origin vectors, minimum 36 published labels. Origins 2018-11-30–2026-10-31; development before 2023, secondary later evaluation. Current candidate selection: pre-2023 MAE by target/horizon. Benchmark: unchanged on matched origins.

series,n,unique_target_periods,mae,rmse
core,46,46,0.251994363197599,0.3407548694238602
cpi,46,46,0.35852987631907185,0.5347053139695055
gdp,45,15,0.36513809658663726,0.4519326807047178
regular_pay,45,45,0.4179703058473056,0.5120506980388615
services,46,46,0.2640815323215846,0.38031089386412953
unemployment,44,44,0.19629612918209258,0.23918850006733264

Uncertainty: prequential 24–36 eligible residuals, 80/95% bands; missing early calibration is explicit. Failure/limits: source archives are not authenticated first releases; small samples, repeated target periods, revision/staleness, changing inflation regimes and pandemic tails; no nominal-coverage guarantee. Approved use: compare conditional research forecasts, not assert exceptional skill.

## Macro: arima_0_1_0_drift

Purpose/targets: nowcast/forecast headline, core and services inflation, regular pay, GDP and unemployment. Inputs and estimator: ARIMA(0,1,0) with estimated mean first difference; no seasonal search. Training: expanding eligible origin vectors, minimum 36 published labels. Origins 2018-11-30–2026-10-31; development before 2023, secondary later evaluation. Current candidate selection: pre-2023 MAE by target/horizon. Benchmark: unchanged on matched origins.

series,n,unique_target_periods,mae,rmse
core,46,46,0.25994915230870025,0.35070204032384633
cpi,46,46,0.36092198121035957,0.5424485417541534
gdp,45,15,0.3275056682563456,0.4094186738625551
regular_pay,45,45,0.4238021015479015,0.5179239506079489
services,46,46,0.27164742623374805,0.3869353990167427
unemployment,44,44,0.19607761250529843,0.24191710306444253

Uncertainty: prequential 24–36 eligible residuals, 80/95% bands; missing early calibration is explicit. Failure/limits: source archives are not authenticated first releases; small samples, repeated target periods, revision/staleness, changing inflation regimes and pandemic tails; no nominal-coverage guarantee. Approved use: compare conditional research forecasts, not assert exceptional skill.

## Macro: ridge_ar12

Purpose/targets: nowcast/forecast headline, core and services inflation, regular pay, GDP and unemployment. Inputs and estimator: 12 own lags, training-only z scores, fixed mean-loss ridge .1. Training: expanding eligible origin vectors, minimum 36 published labels. Origins 2018-11-30–2026-10-31; development before 2023, secondary later evaluation. Current candidate selection: pre-2023 MAE by target/horizon. Benchmark: unchanged on matched origins.

series,n,unique_target_periods,mae,rmse
core,46,46,0.33606369408297704,0.45914510041484424
cpi,46,46,0.42506922081318593,0.5163501790295887
gdp,45,15,2.666557543235407,6.908161670230108
regular_pay,45,45,0.5485100117977438,0.6572586729029595
services,46,46,0.3081561149162335,0.4208730201940174
unemployment,44,44,0.18918680666877064,0.23311072357429333

Uncertainty: prequential 24–36 eligible residuals, 80/95% bands; missing early calibration is explicit. Failure/limits: source archives are not authenticated first releases; small samples, repeated target periods, revision/staleness, changing inflation regimes and pandemic tails; no nominal-coverage guarantee. Approved use: compare conditional research forecasts, not assert exceptional skill.

## Macro: elastic_net_ar12

Purpose/targets: nowcast/forecast headline, core and services inflation, regular pay, GDP and unemployment. Inputs and estimator: 12 own lags, penalty .1, L1 ratio .5, coordinate descent <=100 iterations. Training: expanding eligible origin vectors, minimum 36 published labels. Origins 2018-11-30–2026-10-31; development before 2023, secondary later evaluation. Current candidate selection: pre-2023 MAE by target/horizon. Benchmark: unchanged on matched origins.

series,n,unique_target_periods,mae,rmse
core,46,46,0.29717794598606434,0.4157578051118087
cpi,46,46,0.37259160539485864,0.4553247112548827
gdp,45,15,1.3359287295921427,3.227036257154663
regular_pay,45,45,0.5291200917868518,0.6346830137985864
services,46,46,0.2941204419682401,0.393325764327957
unemployment,44,44,0.21013291075686108,0.26103145550571455

Uncertainty: prequential 24–36 eligible residuals, 80/95% bands; missing early calibration is explicit. Failure/limits: source archives are not authenticated first releases; small samples, repeated target periods, revision/staleness, changing inflation regimes and pandemic tails; no nominal-coverage guarantee. Approved use: compare conditional research forecasts, not assert exceptional skill.

## Macro: ridge_bridge

Purpose/targets: nowcast/forecast headline, core and services inflation, regular pay, GDP and unemployment. Inputs and estimator: Four own lags plus six source values/ages; fixed ridge .1. Training: expanding eligible origin vectors, minimum 36 published labels. Origins 2018-11-30–2026-10-31; development before 2023, secondary later evaluation. Current candidate selection: pre-2023 MAE by target/horizon. Benchmark: unchanged on matched origins.

series,n,unique_target_periods,mae,rmse
core,46,46,0.24021400263501413,0.3276369963843737
cpi,46,46,0.5263257191069696,0.7327378733843187
gdp,45,15,0.9373236005054036,1.1269585374299942
regular_pay,45,45,0.5106492753910875,0.6449013261012717
services,46,46,0.2516391296717782,0.351214893240454
unemployment,44,44,0.28537632653203243,0.34595300430209813

Uncertainty: prequential 24–36 eligible residuals, 80/95% bands; missing early calibration is explicit. Failure/limits: source archives are not authenticated first releases; small samples, repeated target periods, revision/staleness, changing inflation regimes and pandemic tails; no nominal-coverage guarantee. Approved use: compare conditional research forecasts, not assert exceptional skill.

## Macro: factor_bridge

Purpose/targets: nowcast/forecast headline, core and services inflation, regular pay, GDP and unemployment. Inputs and estimator: Training-standardised bridge matrix, two static principal components, ridge .1. Training: expanding eligible origin vectors, minimum 36 published labels. Origins 2018-11-30–2026-10-31; development before 2023, secondary later evaluation. Current candidate selection: pre-2023 MAE by target/horizon. Benchmark: unchanged on matched origins.

series,n,unique_target_periods,mae,rmse
core,46,46,0.3838331185231155,0.5129906027014033
cpi,46,46,1.1430880880924073,1.5070895112663085
gdp,45,15,0.4171543725012153,0.5755629226465184
regular_pay,45,45,0.43561909703085516,0.5432353423436463
services,46,46,0.28587762479658246,0.36652361470931294
unemployment,44,44,0.3697081233829763,0.42547591723566613

Uncertainty: prequential 24–36 eligible residuals, 80/95% bands; missing early calibration is explicit. Failure/limits: source archives are not authenticated first releases; small samples, repeated target periods, revision/staleness, changing inflation regimes and pandemic tails; no nominal-coverage guarantee. Approved use: compare conditional research forecasts, not assert exceptional skill.

## Macro: local_level_kalman

Purpose/targets: nowcast/forecast headline, core and services inflation, regular pay, GDP and unemployment. Inputs and estimator: Local-level filter; Q/R=.25, initial P/R=100, parameters calibrated. Training: expanding eligible origin vectors, minimum 36 published labels. Origins 2018-11-30–2026-10-31; development before 2023, secondary later evaluation. Current candidate selection: pre-2023 MAE by target/horizon. Benchmark: unchanged on matched origins.

series,n,unique_target_periods,mae,rmse
core,46,46,0.3715225229086081,0.4869592173608677
cpi,46,46,0.6497290047633698,0.8750922409334096
gdp,45,15,0.2948138877735865,0.34252858990388885
regular_pay,45,45,0.5960626118126211,0.6728879962300057
services,46,46,0.33728844640668143,0.41476653623214477
unemployment,44,44,0.22378544983905468,0.26244853705288007

Uncertainty: prequential 24–36 eligible residuals, 80/95% bands; missing early calibration is explicit. Failure/limits: source archives are not authenticated first releases; small samples, repeated target periods, revision/staleness, changing inflation regimes and pandemic tails; no nominal-coverage guarantee. Approved use: compare conditional research forecasts, not assert exceptional skill.

## MPC: base_common_sample

Version 2 cut/hold/hike probability model. Target: actual next decision class. Inputs/estimator and exact fixed penalties: macro_completion.py plus technical documentation; empirical/hold variants deliberately omit macro fitting. Expanding training on earlier decisions, development before 2023, later secondary sample. Current challenger selected from development log loss only. Benchmark: empirical and hold90 on common dates.

sample,n,brier,log_loss
pre_2023_development,35,0.3166461166052231,0.8674443449441381
secondary_2023_plus,31,0.46960849863745807,0.8680379777205719

Uncertainty/review: paired five-decision block bootstrap and sparse-bin Wilson intervals, internal only. Failure: scarce cuts/hikes, stale GDP family, structural breaks, unmodelled communication/financial conditions, fixed future macro assumptions. Probabilities are conditional model estimates, not market-implied odds or recommendations.

## MPC: base_timely_gdp

Version 2 cut/hold/hike probability model. Target: actual next decision class. Inputs/estimator and exact fixed penalties: macro_completion.py plus technical documentation; empirical/hold variants deliberately omit macro fitting. Expanding training on earlier decisions, development before 2023, later secondary sample. Current challenger selected from development log loss only. Benchmark: empirical and hold90 on common dates.

sample,n,brier,log_loss
pre_2023_development,35,0.24181970024925548,0.4567697008317681
secondary_2023_plus,31,0.4695097711167383,0.8676602993767899

Uncertainty/review: paired five-decision block bootstrap and sparse-bin Wilson intervals, internal only. Failure: scarce cuts/hikes, stale GDP family, structural breaks, unmodelled communication/financial conditions, fixed future macro assumptions. Probabilities are conditional model estimates, not market-implied odds or recommendations.

## MPC: empirical

Version 2 cut/hold/hike probability model. Target: actual next decision class. Inputs/estimator and exact fixed penalties: macro_completion.py plus technical documentation; empirical/hold variants deliberately omit macro fitting. Expanding training on earlier decisions, development before 2023, later secondary sample. Current challenger selected from development log loss only. Benchmark: empirical and hold90 on common dates.

sample,n,brier,log_loss
pre_2023_development,35,0.4959284614804732,0.835884118958497
secondary_2023_plus,31,0.5888099904550615,1.0501982598192956

Uncertainty/review: paired five-decision block bootstrap and sparse-bin Wilson intervals, internal only. Failure: scarce cuts/hikes, stale GDP family, structural breaks, unmodelled communication/financial conditions, fixed future macro assumptions. Probabilities are conditional model estimates, not market-implied odds or recommendations.

## MPC: expanded

Version 2 cut/hold/hike probability model. Target: actual next decision class. Inputs/estimator and exact fixed penalties: macro_completion.py plus technical documentation; empirical/hold variants deliberately omit macro fitting. Expanding training on earlier decisions, development before 2023, later secondary sample. Current challenger selected from development log loss only. Benchmark: empirical and hold90 on common dates.

sample,n,brier,log_loss
pre_2023_development,35,0.2715881464284727,0.7402046004593177
secondary_2023_plus,31,0.49373922546211546,0.9215263095283048

Uncertainty/review: paired five-decision block bootstrap and sparse-bin Wilson intervals, internal only. Failure: scarce cuts/hikes, stale GDP family, structural breaks, unmodelled communication/financial conditions, fixed future macro assumptions. Probabilities are conditional model estimates, not market-implied odds or recommendations.

## MPC: expanded_empirical_50_50

Version 2 cut/hold/hike probability model. Target: actual next decision class. Inputs/estimator and exact fixed penalties: macro_completion.py plus technical documentation; empirical/hold variants deliberately omit macro fitting. Expanding training on earlier decisions, development before 2023, later secondary sample. Current challenger selected from development log loss only. Benchmark: empirical and hold90 on common dates.

sample,n,brier,log_loss
pre_2023_development,35,0.29399446793447204,0.5132342268163379
secondary_2023_plus,31,0.4791589284291466,0.8950033153191651

Uncertainty/review: paired five-decision block bootstrap and sparse-bin Wilson intervals, internal only. Failure: scarce cuts/hikes, stale GDP family, structural breaks, unmodelled communication/financial conditions, fixed future macro assumptions. Probabilities are conditional model estimates, not market-implied odds or recommendations.

## MPC: expanded_regime

Version 2 cut/hold/hike probability model. Target: actual next decision class. Inputs/estimator and exact fixed penalties: macro_completion.py plus technical documentation; empirical/hold variants deliberately omit macro fitting. Expanding training on earlier decisions, development before 2023, later secondary sample. Current challenger selected from development log loss only. Benchmark: empirical and hold90 on common dates.

sample,n,brier,log_loss
pre_2023_development,35,0.27689075174754546,0.895614159891195
secondary_2023_plus,31,0.5059754825247667,0.9323564623119898

Uncertainty/review: paired five-decision block bootstrap and sparse-bin Wilson intervals, internal only. Failure: scarce cuts/hikes, stale GDP family, structural breaks, unmodelled communication/financial conditions, fixed future macro assumptions. Probabilities are conditional model estimates, not market-implied odds or recommendations.

## MPC: expanded_timely_gdp

Version 2 cut/hold/hike probability model. Target: actual next decision class. Inputs/estimator and exact fixed penalties: macro_completion.py plus technical documentation; empirical/hold variants deliberately omit macro fitting. Expanding training on earlier decisions, development before 2023, later secondary sample. Current challenger selected from development log loss only. Benchmark: empirical and hold90 on common dates.

sample,n,brier,log_loss
pre_2023_development,35,0.17632222797139793,0.38497807969483083
secondary_2023_plus,31,0.493584239340395,0.9210258335032943

Uncertainty/review: paired five-decision block bootstrap and sparse-bin Wilson intervals, internal only. Failure: scarce cuts/hikes, stale GDP family, structural breaks, unmodelled communication/financial conditions, fixed future macro assumptions. Probabilities are conditional model estimates, not market-implied odds or recommendations.

## MPC: expanded_timely_gdp_empirical_50_50

Version 2 cut/hold/hike probability model. Target: actual next decision class. Inputs/estimator and exact fixed penalties: macro_completion.py plus technical documentation; empirical/hold variants deliberately omit macro fitting. Expanding training on earlier decisions, development before 2023, later secondary sample. Current challenger selected from development log loss only. Benchmark: empirical and hold90 on common dates.

sample,n,brier,log_loss
pre_2023_development,35,0.26854533006454806,0.49523137898171926
secondary_2023_plus,31,0.4791368258970875,0.8949045213023245

Uncertainty/review: paired five-decision block bootstrap and sparse-bin Wilson intervals, internal only. Failure: scarce cuts/hikes, stale GDP family, structural breaks, unmodelled communication/financial conditions, fixed future macro assumptions. Probabilities are conditional model estimates, not market-implied odds or recommendations.

## MPC: hold90

Version 2 cut/hold/hike probability model. Target: actual next decision class. Inputs/estimator and exact fixed penalties: macro_completion.py plus technical documentation; empirical/hold variants deliberately omit macro fitting. Expanding training on earlier decisions, development before 2023, later secondary sample. Current challenger selected from development log loss only. Benchmark: empirical and hold90 on common dates.

sample,n,brier,log_loss
pre_2023_development,35,0.5492857142857143,1.013763068139478
secondary_2023_plus,31,0.6730645161290322,1.2242140993595674

Uncertainty/review: paired five-decision block bootstrap and sparse-bin Wilson intervals, internal only. Failure: scarce cuts/hikes, stale GDP family, structural breaks, unmodelled communication/financial conditions, fixed future macro assumptions. Probabilities are conditional model estimates, not market-implied odds or recommendations.

## Rule-based regimes

Known-date inflation>3% and GDP<0 labels; not smoothed latent states. Target: conditional state classification. No fitted transition truth; transition counts and regression ablation show limited sample. Failure: thresholds and publication staleness.

## Official-calendar MPC paths

Descriptive future Bank Rate conditional on the development-selected model. 60 block-resampled parameter fits x100 policy draws; confirmed meetings only, macro fixed. Benchmark: common-interval OIS, normative scenarios. No independent physical coverage calibration; missing future calendar or probabilities fails. Risk: move-size and macro uncertainty omitted.

## Normative rule and loss minimisation

Calibrated percentage-unit scenario model, 12-quarter loss, bounds0–15, 216 assumption cases. Targets: illustrative conditional paths, not observed statutory optimum. Inputs: cutoff CPI/Bank Rate and assumed gap/neutral/weights/lags/persistence. Compare unchanged/Taylor/smoothed rules. No estimated transmission or identified welfare weights. Numerical objective comparisons are internal validation; parameter uncertainty dominates.

## Communications dictionary

Four actual 2026 summary pages; whole-word dictionary counts and review excerpts. No trained sentiment labels, causal or incremental forecast result. Availability delayed beyond publication; same-decision prediction forbidden. Failure: negation, context, source layout and tiny corpus. Manual economic-label validation remains unavailable.

## Sign-restricted shocks and local projections

304 paired MPC events, covariance whitening, 4,096 angles and 21 representative rotations. Target: monetary/information rate contributions and conditional GDP/CPI responses. Retrospective outcomes, lagged controls and h+1 HAC. Primary Bank Rate IV weak in 100% of cases; AR grid boundary flagged. Benchmark: raw/opposite-sign shocks and lead diagnostics. All economic exclusion/two-shock assumptions remain; generated-shock uncertainty is not fully covered. No precise causal policy certification.

## SONIA OIS interval analytics

Zero rates and exp(-zt) discounting; annual continuous interval forwards. Fitted latest-vintage curve, not executable quote archive. Daily-compounding conversion and 17:00 UTC source-date approximation. Tests: analytic discount-forward identity. Basis/premia sensitivities are not estimated physical expectations.

## Named-gilt price and cashflow engine

DMO named regular conventional bonds2015–17, seasoning2014. QuantLib actual/actual semiannual/T+1 with inclusive record date. 1375 seasoned quote checks; 99.56% within£.01. First stubs/mismatches retained. Target: price, accrual, coupon rights, DV01, convexity, fixed-capital accounting. Independent numerical oracle is not independent research endorsement. No executable-fill validation.

## Reference-mark RV benchmarks

Original2s5s, declared2s10s/butterfly/front-end, both directions/all costs. Lagged universe and sizing, delayed entry,30 months, fixed£1m capital. Inputs: revised reference dirty marks, coupon entitlement, entry Bank Rate proxy, assumed funding/borrow/spreads. Benchmarks: cash/opposite direction; front-end is directional, not equal-neutral risk. No training or alpha claim for insufficient macro overlap. Failure: unavailable future marks, invented repo/borrow, missing collateral/capacity. Gross/net and adverse outcomes remain.
