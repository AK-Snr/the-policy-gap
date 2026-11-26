# Portfolio evidence reconciliation — 26 November 2026

**Source commit:** `3d4d7bedc4ee73e3a46e4cbc5b402e1d3e29e2c9`. Read-only independent arithmetic checks of archived outputs, not a fresh model training run.

## Frozen research integrity

All nine file SHA-256 values in `research/holdout_freeze.json` were independently computed from commit-pinned GitHub bytes and matched. The hash implementation passed the standard ASCII "abc" known-answer test. No frozen files or research outputs were edited.

## Archived output reconciliation

| Check | Result |
|---|---|
| `outputs/tables/mpc_holdout_forecasts.csv` | 81 forecast rows, 27 distinct events, three models |
| Probability domain and sum | All finite in [0,1]; maximum sum deviation 2.22e-16 |
| Training last-event timestamp | Earlier than the prediction event in every row |
| Row Brier and log-loss values | Recomputed from probabilities and outcomes; exact observed agreement |
| `mpc_holdout_metrics.csv` | All three grouped counts, mean Brier scores and log losses reproduced within 1e-10 |
| `macro_holdout_forecasts.csv` | 183 rows; actual minus forecast equals stored error in every row |
| Macro target availability | Stored target timestamps later than forecast origins in all rows |
| `macro_holdout_metrics.csv` | All six model/series group counts, MAE and RMSE reproduced within 1e-10 |
| `outputs/strengthening/tables/futures_event_metrics.csv` | All 48 net P&L rows reconcile as gross less costs; maximum absolute difference 1.14e-13 GBP |

Brier score was computed as the sum of squared errors across the three outcome classes; log loss as the negative natural logarithm of the reported probability of the realised outcome. Macro MAE and RMSE were computed from actual-minus-forecast errors. All calculations used independently written arithmetic, not the project's model-training routines.

## Boundaries

This establishes internal numerical consistency of selected stored outputs, and preservation of the nine frozen input/code files. It does not independently recreate source-vintage data, forecast generation, causal estimation, futures prices, cost assumptions, instrument-level trade construction or the complete publication pipeline. A timestamp check alone does not rule out all leakage. The original retrospective holdout remains distinct from prospective evaluation; no executable alpha or investment endorsement is asserted. See [validation record](completion/validation_record.md), [red-team review](completion/red_team_review.md) and [contributions](../CONTRIBUTIONS.md).

No research figures or existing files were changed for this evidence record.
