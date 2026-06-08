# Development Guide

## Setup

### Prerequisites

- [UV](https://docs.astral.sh/uv/)
- Node.js 20+
- [pre-commit](https://pre-commit.com/)

### Git Hooks

```bash
pre-commit install
pre-commit install --install-hooks
pre-commit install --hook-type commit-msg
```

Commits must follow [Conventional Commits](https://www.conventionalcommits.org/):

```
feat: add streaming chat support
fix: handle provider timeout gracefully
docs: update API examples
```

## Backend

```bash
cd backend
uv pip install -e ".[dev]"
uvicorn app.main:app --reload
```

**Lint / Format (Ruff):**

```bash
cd backend
ruff check . --fix
ruff format .
```

**Test:**

```bash
pytest
```

**DB Migrations:**

```bash
cd backend
alembic revision --autogenerate -m "description"
alembic upgrade head
```

## Frontend

```bash
cd frontend
npm install
npm run dev
```

**Lint / Format:**

```bash
cd frontend
npm run lint:fix
npm run format
```

## Markdown

```bash
markdownlint --fix "**/*.md"
```

## Run Everything

```bash
# All hooks on all files
pre-commit run --all-files

# Specific hook
pre-commit run ruff --all-files
```

## Docker

```bash
docker-compose up
```

- Frontend: http://localhost:3000
- API docs: http://localhost:8000/docs
