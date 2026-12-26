PY := .venv/bin/python
export PYTHONPATH := src:.
.PHONY: setup demo check live kill results
setup:            ## one time: installs the small part, no models
	@test -x $(PY) || uv sync --extra dev --python 3.11
demo: setup       ## opens the product on http://localhost:4100, no key and no model needed
	$(PY) -m sabab.server
check: setup      ## all tests, 25 kills, and the five promises
	$(PY) -m ruff check src evals tests
	$(PY) -m pytest
	$(PY) -m evals.chaos sealed 25 --weeks 9
	$(PY) -m evals.promises
kill: setup       ## the long version: the whole bank, 60 kills
	$(PY) -m evals.chaos sealed 60 --save
live: setup       ## uses the keys in .env, shows the cost first, stops at 3 dollars
	@$(PY) -m sabab.live
