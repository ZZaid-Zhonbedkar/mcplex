.PHONY: install test lint typecheck check build clean

install:
	python -m pip install -e ".[dev,server]"

test:
	python -m pytest

lint:
	python -m ruff check .

typecheck:
	python -m mypy src

check: lint typecheck test

build:
	python -m build
	python -m twine check dist/*

clean:
	find . -type d -name __pycache__ -prune -exec rm -rf {} +
	rm -rf .pytest_cache .mypy_cache .ruff_cache build dist
