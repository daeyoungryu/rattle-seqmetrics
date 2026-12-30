PYTHON ?= python3
THREADS ?= 4
export THREADS

.PHONY: engine test benchmark expanded wheel negative
engine:
	bash scripts/build.sh

test:
	$(PYTHON) -m pytest -q tests

benchmark:
	$(PYTHON) -m benchmarks.run --extended --repeats 12

expanded:
	$(PYTHON) -m benchmarks.expanded --repeats 6

wheel:
	$(PYTHON) -m build --wheel

negative:
	bash scripts/negative.sh
