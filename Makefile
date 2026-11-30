PY = .venv/bin/python
.PHONY: setup ingest research extra-data study publish holdout test lint dashboard reproduce verify-release strengthen verify-strengthening us-research
setup:
	python3 -m venv .venv
	$(PY) -m pip install -r requirements-completion.lock
	$(PY) -m pip install --no-deps -e .
ingest:
	$(PY) -m policy_gap.pipeline ingest
research:
	$(PY) -m policy_gap.pipeline research
extra-data:
	$(PY) -m policy_gap.completion_data ingest
study:
	$(PY) -m policy_gap.completion_run research
publish:
	$(PY) -m policy_gap.completion_publish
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
us-research:
	$(PY) -c "from policy_gap.us_research import ingest_us; ingest_us()"
holdout:
	$(PY) -m policy_gap.holdout
verify-release: test lint
	$(PY) -m policy_gap.release_verify --reproduce
reproduce:
	$(MAKE) research
	$(MAKE) holdout
	$(MAKE) study
	$(MAKE) publish
	$(MAKE) verify-release
