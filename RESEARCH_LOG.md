# Research execution record

Scope and results are factual development evidence; this file is a compact audit, not a completion claim.

- Confirmed personal educational use; saved original mandate and research governance.
- Downloaded and hashed 184 public-source payloads. Initial BoE direct links required documented query parameters. ONS HTTP 429 halted part of the first archive run; serial spaced requests subsequently completed all listed archives. No access restrictions were bypassed.
- Reproduced and fixed monthly period parsing for pandas, and discovered older OIS workbook sheet-name differences. Regression/source tests now cover those processing paths.
- Collected 63,483 ONS snapshot observations; 740 latest eligible series-period observations at 24 November 2026 00:00 UTC. Audit found zero row update timestamps later than their snapshot release.
- Generated 345 archived development forecast rows (86 CPI and 29 GDP targets × three models), latest-vintage development diagnostics, current forecasts, normative assumption grid, OIS forwards and event correlations. AR(1) failed to beat simple comparators; no period or outlier was removed to improve results.
- OIS usable date 20 November 2026 under conservative cutoff. UKMPD 421 announcement/press-conference records. These are fitted market and source event diagnostics, not executable strategies.
- Generated development publications, tested ten UI views, inspected overview and OIS browser rendering. Fifteen tests and Ruff pass. Final holdout and all investment performance remain uncomputed.

Next research work: authenticate MPC decisions, broaden macro features, finish chronology/first-release and literature review, finalise prospective protocol; then fit calibrated MPC probabilities, align three-path horizons and validate an economically defensible costed RV strategy. See CURRENT_STATE.md for the handoff checkpoint.
