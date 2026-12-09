.PHONY: up down reset test lint format fmt migrate

up:
	docker compose up --build

down:
	docker compose down

reset:
	docker compose down -v

test:
	pytest --cov=src/couriertrack --cov-report=term-missing

lint:
	ruff check . && ruff format --check .

format fmt:
	ruff check --fix . && ruff format .

migrate:
	alembic upgrade head