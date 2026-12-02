# Tareas de desarrollo. Requiere `just` (opcional): los mismos comandos están en README.md.
# Asume `uv` y Node.js disponibles.

default:
    @just --list

setup:
    uv sync --locked --all-extras --all-packages
    npm install
    uv run python scripts/export_openapi.py
    npm run generate --workspace packages/api-client

api:
    uv run uvicorn nexora_api.main:app --reload --host 127.0.0.1 --port 8000

web:
    npm run dev:web

test:
    uv run pytest
    npm run test:web

check:
    uv run ruff check .
    uv run ruff format --check .
    uv run mypy
    uv run python scripts/verify_isolation.py
    uv run python scripts/check_licenses.py
    npm run typecheck
    npm run lint:web
    npm run build:web

openapi:
    uv run python scripts/export_openapi.py
    npm run generate --workspace packages/api-client

docker-check:
    docker compose --profile tools build
    docker compose --profile tools run --rm office --version
