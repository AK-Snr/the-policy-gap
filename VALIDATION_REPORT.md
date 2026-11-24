# Validation report — 24 November 2026

**Acceptance withheld: incomplete Tier 1. This is an AI self-review, not independent model validation.**

Executed verification:

- Numerical and pipeline pytest suite, including all ten Streamlit workspaces: 15 passed.
- Ruff static checks: passed.
- Cached end-to-end research command: completed, generating source-derived tables, PDF, workbook and briefing deck. A second run reproduced all ten CSV outputs byte-for-byte; four workbook data sheets reconciled numerically to their CSVs (tolerance 1e-12).
- Historical archive download: 184 payloads verified, zero outstanding download errors (132 CPI and 47 GDP archived snapshots plus five current/market payloads).
- Historical source audit: no observation-level update timestamp later than its snapshot's reported release timestamp in the collected CPI/GDP archives. ONS archive-index update dates describe replacement/archival timing and are not used as original release timestamps.
- Browser inspection: overview and yield-curve view visibly rendered; curve/date control, plot and forwards table present. Automated execution tests cover the ten views. Exhaustive keyboard, screen-reader and responsive visual validation is not complete.

Meaningful test coverage: discount/forward identity; par and zero-coupon closed-form bond prices; DV01 sign, neutral sizing and convexity approximation; long/short cash accounting and cost monotonicity; valid and invalid probabilities; OLS extrapolation; snapshot revisions and as-of exclusion; midnight conservative availability; duplicate snapshot rejection; post-release revision rejection; cache tampering; actual source hashes; chronological forecast origins and unseen targets; no 2023+ evaluation; curve uniqueness and cutoff; dashboard execution.

Development evidence: 86 CPI and 29 GDP target periods per benchmark before 2023. CPI AR(1) MAE ≈0.29245 vs unchanged ≈0.29070 percentage points; GDP AR(1) MAE ≈3.49351 vs unchanged ≈3.07241 and expanding mean ≈1.80874. These are point metrics, not statistical significance tests. Negative AR(1) outcomes retained.

Not verified: exact source first-release completeness; contemporaneous market vintages; current forecast uncertainty; probabilistic MPC calibration; causal identification; matched three-path gaps; executable instruments/costs; complete backtesting/accounting; portfolio risk decomposition; external replication. Workbook formulas are provided but no spreadsheet calculation engine has recalculated them. Workbook data tables are generated from the same CSV calculations; no independent pricing library comparison has occurred. PDF and slide files have been generated but exhaustive rendered publication QA remains pending.

Final holdout: NOT EVALUATED. Investment performance: NOT COMPUTED. No hypothesis H0–H5 has been statistically accepted or rejected. No aggregate institutional-quality score awarded at this stage.
