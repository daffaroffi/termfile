.PHONY: install dev test coverage run lint clean

PYTHON ?= python3

install:
	$(PYTHON) -m pip install .

dev:
	$(PYTHON) -m pip install -e . pytest

test:
	$(PYTHON) -m pytest tests/

coverage:
	$(PYTHON) -m pytest tests/ --cov=src --cov-report=term-missing

run:
	$(PYTHON) -m termfile

lint:
	$(PYTHON) -m py_compile src/termfile/cli.py

clean:
	find . -name '__pycache__' -type d -exec rm -rf {} +
	rm -rf build dist *.egg-info .pytest_cache .coverage
