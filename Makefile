PY = .venv/bin/python
.PHONY: carry-trend carry-trend-ibkr economic-trend world-trend decision-forecast decision-job decision-job-status decision-job-sync decision-job-remove forecast-record forecast-score forecast-verify kelly models deferred regimes restore setup ingest research extra-data study publish holdout test lint dashboard reproduce verify-release strengthen verify-strengthening
setup:
	python3 -m venv .venv
	$(PY) -m pip install -r requirements-completion.lock
	$(PY) -m pip install --no-deps -e .
restore:
	$(PY) -m policy_gap.restore all
ingest:
	$(PY) -m policy_gap.restore original
research:
	$(PY) -m policy_gap.pipeline research
extra-data:
	$(PY) -m policy_gap.restore completion
study:
	$(PY) -m policy_gap.completion_run research
publish:
	$(PY) -m policy_gap.completion_publish
regimes:
	$(PY) -m policy_gap.regimes
strengthen:
	$(PY) -m policy_gap.strengthening
	$(PY) -m policy_gap.strengthening_report
verify-strengthening:
	$(PY) -m policy_gap.strengthening --verify
test:
	$(PY) -m pytest -q --junitxml=outputs/completion/test-results.xml
lint:
	.venv/bin/ruff check src tests
dashboard:
	$(PY) -m streamlit run src/policy_gap/dashboard.py --server.address 127.0.0.1
holdout:
	$(PY) -m policy_gap.holdout
verify-release: test lint
	$(PY) -m policy_gap.release_verify --reproduce
reproduce:
	$(MAKE) research
	$(MAKE) holdout
	$(MAKE) study
	$(MAKE) verify-release
	$(MAKE) strengthen
	$(MAKE) verify-strengthening
	$(MAKE) regimes
	$(MAKE) models
	$(MAKE) kelly
	$(MAKE) carry-trend

deferred:
	$(PY) -m policy_gap.deferred

models:
	$(PY) -m policy_gap.term_models

kelly:
	$(PY) -m policy_gap.rate_kelly

carry-trend:
	$(PY) -m policy_gap.carry_trend

carry-trend-ibkr:
	$(PY) -m policy_gap.carry_trend_ibkr

economic-trend:
	$(PY) -m policy_gap.economic_trend

world-trend:
	$(PY) -m policy_gap.world_trend develop
	$(PY) -m policy_gap.world_trend test

decision-forecast:
	$(PY) -m policy_gap.decision_forecast develop
	$(PY) -m policy_gap.decision_forecast test
	$(PY) scripts/decision_swap_check.py

decision-job:
	$(PY) scripts/decision_job.py install

decision-job-status:
	$(PY) scripts/decision_job.py status

decision-job-sync:
	$(PY) scripts/decision_job.py sync

decision-job-remove:
	$(PY) scripts/decision_job.py remove

forecast-record:
	$(PY) -m policy_gap.forecast_log record
	$(PY) -m policy_gap.forecast_log score

forecast-score:
	$(PY) -m policy_gap.forecast_log score

forecast-verify:
	$(PY) -m policy_gap.forecast_log verify

.PHONY: sterling sterling-record sterling-verify
sterling:
	$(PY) -m policy_gap.sterling replay

sterling-record:
	$(PY) -m policy_gap.sterling record

sterling-verify:
	$(PY) -m policy_gap.sterling verify

.PHONY: mpc sterling-daily
mpc:
	$(PY) -m policy_gap.mpc_forecast replay

sterling-daily: sterling-record
	$(PY) -m policy_gap.mpc_forecast record
	$(MAKE) sterling-verify
	$(MAKE) sterling-view

.PHONY: sterling-view
sterling-view:
	$(PY) -m policy_gap.sterling_view

.PHONY: paper-daily
paper-daily:
	$(MAKE) -k sterling-daily forecast-record forecast-verify sonia-record

.PHONY: sonia-test
sonia-test:
	$(PY) -m policy_gap.sonia_book

.PHONY: sonia-accrual
sonia-accrual:
	$(PY) -m policy_gap.sonia_accrual

.PHONY: sonia-spread
sonia-spread:
	$(PY) -m policy_gap.sonia_spread

.PHONY: sonia-record
sonia-record:
	$(PY) -m policy_gap.sonia_monitor

.PHONY: sonia-verify
sonia-verify:
	$(PY) -m policy_gap.sonia_monitor --verify

.PHONY: sonia-cost
sonia-cost:
	$(PY) -m policy_gap.sonia_cost

.PHONY: sonia-settlements
sonia-settlements:
	$(PY) -m policy_gap.sonia_settlements
