# Jamshidbekpy-Structure

Production-ready project template for building Django APIs + background jobs + Telegram bot.

## Stack

- **Backend**: Django, DRF
- **Background jobs**: Celery, `django-celery-beat`
- **Broker/Result**: RabbitMQ, Redis
- **Bot**: Aiogram (Telegram)
- **Tooling**: Ruff (lint/format), Pytest, Pre-commit

## Requirements

- **Python**: `3.13` (see `.python-version`)
- **uv**: dependency manager (`uv.lock` is the source of truth)
- **Task runner**: [go-task/task](https://taskfile.dev) (recommended)
- **Docker** (optional): for full local stack (PostgreSQL + RabbitMQ + Redis + services)

## Project structure

```text
apps/                 Django apps (your business modules)
  base/               Example app
bot/                  Aiogram bot
core/                 Django project settings/urls/asgi/wsgi/celery
requirements/         Legacy (not used when installing via uv)
static/ templates/    Project-level static/templates
manage.py             Django entrypoint (defaults to dev settings)
docker-compose.yml    Full local stack
Taskfile.yml          Convenience commands (task ...)
pyproject.toml        Dependencies (project metadata)
uv.lock               Locked dependency versions for uv
```

## Configuration (.env)

Copy `.env.example` to `.env` and adjust values.

- **Django**
  - `SECRET_KEY`
  - `DJANGO_SETTINGS_MODULE` (default: `core.settings.develop`)
- **Database**
  - `DATABASE_URL` (optional; if not set, sqlite is used)
- **Celery**
  - `CELERY_BROKER_URL`
  - `CELERY_RESULT_BACKEND`
- **RabbitMQ**
  - `RABBITMQ_USER`
  - `RABBITMQ_PASSWORD`
- **Bot**
  - `BOT_TOKEN`

Notes:
- In **Docker**, `DATABASE_URL` typically points to `db` host.
- On **local (non-Docker)**, use `localhost` or keep `DATABASE_URL` empty to use sqlite.

## Quick start (local)

1) Prepare environment

- Copy `.env.example` → `.env` and fill values
- Ensure Python `3.13` is active

2) Install dependencies

```bash
task install
```

This installs into `.venv` using `uv sync --frozen` (from `pyproject.toml` + `uv.lock`).

3) Run Django

```bash
task run
```

4) Migrations

```bash
task migrate
task makemigrations
```

## Code quality

```bash
task format
task lint
task lint-fix
task test
```

## Creating a new app inside `apps/`

Option A (Django command):

```bash
python manage.py startapp users apps/users
```

Option B (Taskfile shortcut):

```bash
task startapp APP=users
```

Note: `task startapp` auto-creates `apps/<APP>` directory.

Then add the app to `core/settings/base.py` → `PROJECT_APPS`:

- `"apps.users"`

## Pre-commit

```bash
task precommit-install
task precommit
```

## Docker

```bash
task docker-up
task docker-down
```

### Services

`docker-compose.yml` starts:

- `web` (Django)
- `db` (PostgreSQL)
- `rabbitmq` (broker)
- `redis` (result backend)
- `celery` (worker)
- `celery-beat` (scheduler)
- `flower` (monitoring)
- `daphne` (ASGI)
- `bot` (Aiogram)

## Celery

These are already wired in `docker-compose.yml`:

- Worker: `celery -A core worker --loglevel=info`
- Beat: `celery -A core beat --loglevel=info --scheduler django_celery_beat.schedulers:DatabaseScheduler`

## Troubleshooting

- **Tests try to connect to docker DB (`host=db`)**
  - Remove/adjust `DATABASE_URL` in your local `.env`, or set it to `localhost`.
  - If `DATABASE_URL` is not set, the project falls back to sqlite.

- **Static/templates paths look wrong**
  - `BASE_DIR` is resolved from `core/settings/` to the repo root; keep `static/` and `templates/` at root level.

- **`uv sync` fails with network timeout**
  - Increase timeout (example): `UV_HTTP_TIMEOUT=300 task install`
