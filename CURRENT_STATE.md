# THE POLICY GAP — current state

## DONE
- Personal research use confirmed. Original mandate: research/MASTER_MANDATE.md.
- Python package, pinned environment, CLI/Makefile, conservative snapshot-as-of layer.
- 184 verified source payloads: 132 CPI + 47 GDP archives, current CPI/GDP, OIS archive/latest, UKMPD.
- 63,483 ONS rows; 345 pre-2023 archived development forecasts, three simple models.
- Normative assumption surface; OIS forwards; source UKMPD descriptive associations.
- Tested bond risk, DV01-neutral sizing, basic cash accounting; no investment simulation.
- Ten-view terminal and development PDF/XLSX/PPTX/memos; disclosures and governance docs.
- 15 tests and Ruff pass; cached research completed. Ten CSVs reproduced byte-for-byte; four workbook data sheets reconciled. No holdout or alpha claims.
- Local Git repository checkpointed on main; no remote or external publication.

## IN PROGRESS
- Tier 1 foundation, not final research acceptance. Phase table: PROJECT_STATUS.md.

## NEXT
- Finish verified literature and data chronology/first-release audit.
- Ingest authenticated MPC decision/vote/calendar history. Additional Bank Rate CSV downloaded but not integrated; metadata beside it.
- Broaden macro inputs; uncertainty and calibration; descriptive MPC model.
- Align three paths and conventions; preregister/freeze full executable primary protocol.
- Build costed instrument-based DV01-neutral RV simulation, risk attribution, ablations and final holdout.
- Independent validation, full UI/accessibility and publication visual checks.

## BLOCKED
- No current human action required. Full research remains incomplete; do not describe it as finished.

## IMPORTANT DECISIONS
- UK core first. No synthetic empirical data, live trading, implied institution affiliation or hidden negative results.
- ONS row updateDate is not original first publication. Snapshot description.releaseDate supplies conservative vintage availability; archive-index dates generally describe replacement.
- Pre-2023 development only. 2023+ evaluation untouched. Archived targets are earliest collected estimates, not guaranteed first releases.
- OIS is latest-vintage SONIA fitted curves; continuous annual percentages. No direct physical Bank Rate expectation.
- Taylor output gaps/neutral rates are assumptions. No three-path gap or optimum-policy claim yet.
- Reproduce: make test; make lint; make research. Dashboard: make dashboard, localhost:8501.
