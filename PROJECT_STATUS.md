# Research status — 20 December 2026

The [sterling study](reports/strengthening/sterling.md) adds scheduled MPC forecasts, Bank Rate and SONIA estimates, risk and return predictions, and paper accounts. The one-week classifier scored 58/64. Neither the probability test against market prices nor the portfolio profitability tests passed. The forward study is collecting new observations.

The [December addendum](reports/strengthening/research_addendum.md) covers daily SONIA signals, monthly walk-forward selection, an earlier fitted-curve challenge, meeting sensitivity and the corrected forecast split. The development selector chose cash. All active alternatives failed the joint robustness screen. The table below describes the November core study at its original information cutoff.

The expanded public-data study is implemented. Final release evidence is in reports/completion/validation_record.md and release_validation.json. Institutional execution/independent-human-validation acceptance is not claimed.

| Workstream | Implemented evidence | Material limit |
|---|---|---|
| Data |545 source hashes;9 series;200,586 snapshots;743 GDP vintage months; SQLite | Retrieved archives, conservative availability and quarantines |
| Forecasts |6 targets/11 models, multiple horizons, bands, matched scores/HAC | Mixed gains, wide GDP bands; repeated targets and secondary later sample |
| Policy |90 decisions, calibration/bootstrap, official-calendar paths |31 later matched decisions, sparse classes, fixed future macro assumptions |
| Normative | Taylor/smoothed/forward rules and 216 loss cases | Calibrated gaps/neutral/weights/transmission; not a solved NK equilibrium |
| Communications |4 official pages, dictionary counts/excerpts | Incomplete historical corpus; no manual sentiment validation |
| Identification | Sign restrictions,21 rotations, structural LP, IV/AR/placebos | Weak primary IV; exclusion/precise effects not established |
| Instruments/risk | DMO/QuantLib, named-gilt accounting, costs, primary strategies, full repricing | Reference mids,30 months, assumed costs/collateral; no executable alpha |
| Interface/publication |10 industrial workspaces; paper/memos/deck/workbook/guide/model cards | Internal bounded QA; independent review not claimed |

The previously missing causal and market calculations now run and are tested. Their findings are limited identification and negative costed reference-price evidence. They cannot truthfully be relabelled guaranteed causality or tradability. The 30-item acceptance matrix maps the final-package requirements to artifacts and grades.
