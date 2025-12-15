PYTHON ?= python
PIP ?= pip

.PHONY: install dev lint format test

install:
	$(PIP) install -r requirements.txt

dev:
	uvicorn app.main:app --reload

lint:
	ruff check app tests

format:
	black app tests

test:
	pytest

migrate:
	alembic upgrade head

seed:
	$(PYTHON) scripts/seed_data.py

reset-db:
	$(PYTHON) -c "from app.db.session import reset_database; reset_database()"
