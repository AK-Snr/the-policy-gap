# Research release validation — 24 November 2026

PASS for the public-data educational release. 51 tests, Ruff, 545 source hashes and unchanged v1 frozen inputs verified. Repeated study computation reproduces all 70 original/expanded CSV tables byte-for-byte. 26 workbook table sheets and 20,252 rows reconcile with source CSVs; six formula cells were independently recalculated by LibreOffice.

PDF page counts: research_paper: 22; learning_guide: 5; executive_memorandum: 2; monetary_policy_memorandum: 2; research_briefing: 15. The 15-slide presentation contains actual generated figures and was rendered to PDF. Full-page contact sheets plus selected full-size pages were visually inspected; interface controls and responsive views were checked in the browser. Scope and observations are recorded in the linked JSON records.

This is internal computational and visual validation, not independent human review. All ten dashboard workspaces run; assistive-technology and cross-browser exhaustiveness are not claimed. The causal analysis now includes identification sensitivities and weak-IV inference; weak relevance limits effects. Market calculations are independently checked against DMO/QuantLib, with named-instrument cash accounting, costs and scenarios, but source mids/assumed financing do not certify executable fills. Full institutional execution acceptance remains unsupported.

Detailed evidence: release_validation.json, interface_validation.json, publication_visual_validation.json, workbook_recalculation.json, acceptance_matrix.csv and red_team_review.md.
