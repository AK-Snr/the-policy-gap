# Known limitations

- Full master mandate is not complete. Do not infer completion from working software or generated publications.
- Only CPI and GDP are ingested from the macro universe. Labour, wages, services inflation, credit, fiscal and energy features remain to be added.
- Historical ONS snapshots begin in the mid-2010s, with earlier observations inside each snapshot. Earlier point-in-time evaluation is unavailable from this collection.
- Release metadata can be midnight/date-only. Availability is conservatively delayed to a subsequent UTC day; no intraday macro research is supported.
- Source archives retrieved today may contain retrospective corrections; original source first-release completeness has not been independently authenticated. Earliest archived estimates are not guaranteed first releases.
- Latest-vintage OIS archives are fitted/revisable, do not provide executable spreads or term-premium estimates, and are not validated contemporaneous market vintages.
- UKMPD factors use underlying market data, can be revised and can be constructed over a full sample. Source rights include underlying LSEG data. No source-data redistribution is authorised.
- Normative output-gap and neutral-rate inputs are explicit assumptions. The range is not an uncertainty interval. GDP growth is not an output gap.
- MPC policy probabilities and normative/descriptive/market path alignment remain unimplemented. No policy gaps are reported.
- Forecast intervals, calibration, regimes, causal transmission, formal forecast comparison, robustness and ablations remain incomplete. Final holdout is untouched by evaluation.
- No RV simulation, realistic transaction costs, financing/carry attribution, comprehensive portfolio engine or validated trade recommendations exist.
- Current PDFs/slides/workbook are development artifacts, not the final publication suite; workbook formula recalculation and publication visual QA remain pending.
- The UI explicitly identifies missing analyses. Testing verifies execution and two browser views, not exhaustive accessibility or UX compliance.
- Numerical reproducibility is supported by pinned packages and cached inputs; independent external reproduction and a clean-environment reinstall have not been completed.
- No ongoing monitoring or recurring schedule is configured. No external validation or institutional affiliation is implied.
