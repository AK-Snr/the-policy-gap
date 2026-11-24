PY = .venv/bin/python
.PHONY: setup ingest research test lint dashboard reproduce
setup:
	python3 -m venv .venv
	$(PY) -m pip install -r requirements.lock
	$(PY) -m pip install --no-deps -e .
ingest:
	$(PY) -m policy_gap.pipeline ingest
research:
	$(PY) -m policy_gap.pipeline research
test:
	$(PY) -m pytest -q
lint:
	.venv/bin/ruff check src tests
dashboard:
	$(PY) -m streamlit run src/policy_gap/dashboard.py --server.address 127.0.0.1
holdout:
	$(PY) -m policy_gap.holdout
reproduce: test research
