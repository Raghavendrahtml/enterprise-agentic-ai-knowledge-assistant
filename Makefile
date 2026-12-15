.PHONY: install dev test lint run docker-up docker-down ingest demo

install:
	python -m pip install -e ".[dev]"

dev:
	uvicorn app.main:app --reload --host 127.0.0.1 --port 8000

test:
	pytest

lint:
	ruff check app tests scripts
	ruff format --check app tests scripts

run:
	uvicorn app.main:app --host 127.0.0.1 --port 8000

docker-up:
	docker compose up --build

docker-down:
	docker compose down

ingest:
	python scripts/seed_documents.py

demo:
	python scripts/demo_query.py
