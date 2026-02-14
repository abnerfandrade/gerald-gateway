.PHONY: mock-up mock-down db-schema

mock-up:
	docker compose up --build -d

mock-down:
	docker compose down

db-schema:
	psql $$DATABASE_URL -f db/schema.sql

dev:
	uvicorn --factory app:create_app --host 0.0.0.0 --port 8000 --reload
