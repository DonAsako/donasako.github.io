default:
    @just --list

install:
    uv sync
    uv run pre-commit install

check:
    uv run pre-commit run --all-files

test:
    uv run pytest

build:
    uv run python -m donasako

serve: build
    uv run python -m http.server --bind 127.0.0.1 --directory dist 8000
