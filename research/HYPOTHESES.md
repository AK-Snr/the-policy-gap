# Hypothesis register v1 — registered before holdout evaluation

All hypotheses currently UNTESTED. Historical latest-vintage diagnostics are not primary evidence. No final holdout evaluation is authorised by the software until chronology and complete inputs are independently reviewed. Freeze configuration and source hashes before that evaluation; any alteration is a new experiment.

| ID | Hypothesis / variables | Horizon | Benchmark / test | Falsification / confounders |
|---|---|---|---|---|
| H0 | Gaps add no predictive content for rates/returns conditional on carry and duration | 1/3/6 months | nested forecast comparison; block bootstrap, 5% familywise Holm threshold | cannot reject with adjusted p≥.05; overlapping horizons, revised data, costs |
| H1 | Macro-informed forecasts improve policy-path error | next MPC, 3/6/12 months | unchanged-rate and empirical-frequency benchmarks; Brier/log score and MAE; paired block bootstrap | no improvement outside training; breaks and class imbalance |
| H2 | Lagged inflation/growth regimes change reaction-function coefficients | next MPC | constant-coefficient model; chronological stability test | no stable OOS improvement; small regime samples |
| H3 | Target/path/QE surprises have different yield responses | announcement windows | zero-response and single-factor models; robust coefficient tests | factors not identified or window contamination; information effects |
| H4 | Descriptive minus OIS rate predicts subsequent comparable forward changes | 1/3/6 months | carry/level/slope controls; HAC inference with overlapping-horizon lags | no incremental OOS error reduction; risk-premium compensation |
| H5 | Macro-conditioned DV01-neutral curve RV improves net simulated performance | monthly | unconditional same-exposure curve strategy and cash; block bootstrap | no stable net improvement under doubled costs; hidden directionality |

Information sets: only authenticated releases available before signal time; models estimated with earlier outcomes only; event-time returns require licensed intraday data. Targets, sample endpoints and embargo lengths must be finalised from verified source coverage before locking the executable primary protocol. No random train/test split. Report all failed trials. GDP/inflation AR(1) latest-vintage diagnostics are development checks, not tests of H1.
