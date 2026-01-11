.PHONY: help install install-dev test test-unit test-integration test-property lint format type-check clean build

help:  ## Show this help message
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-20s\033[0m %s\n", $$1, $$2}'

install:  ## Install package
	pip install -e .

install-dev:  ## Install package with development dependencies
	pip install -e .[dev]

test:  ## Run all tests
	pytest

test-unit:  ## Run unit tests only
	pytest -m "not integration and not property"

test-integration:  ## Run integration tests only
	pytest -m integration

test-property:  ## Run property-based tests only
	pytest -m property

lint:  ## Run linting
	flake8 agent_skills_kit tests

format:  ## Format code
	black agent_skills_kit tests
	isort agent_skills_kit tests

type-check:  ## Run type checking
	mypy agent_skills_kit

clean:  ## Clean build artifacts
	rm -rf build/
	rm -rf dist/
	rm -rf *.egg-info/
	rm -rf htmlcov/
	find . -type d -name __pycache__ -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete

build:  ## Build package
	python -m build

dev-setup:  ## Set up development environment
	python -m venv venv
	. venv/bin/activate && pip install -e .[dev]

coverage:  ## Run tests with coverage report
	pytest --cov=agent_skills_kit --cov-report=html --cov-report=term