PYTHON ?= $(if $(wildcard .venv/bin/python),.venv/bin/python,python)
.PHONY: setup preflight check test all baseline up down status submit-check clean
setup:
	@if command -v uv >/dev/null; then uv sync --locked; else python -m venv .venv && .venv/bin/python -m pip install --require-hashes -r requirements.lock; fi
check:
	$(PYTHON) run.py check CP$(CP)
preflight test all baseline up down status submit-check clean:
	$(PYTHON) run.py $@
