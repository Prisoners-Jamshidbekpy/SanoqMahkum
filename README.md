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

## Extra documentation

Attendance module and mobile face-compare API notes: `attendance_readme_papka/` — start with
[`attendance_readme_papka/attendance_camera.md`](attendance_readme_papka/attendance_camera.md).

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

## Hikvision FaceID event server

`tests/HicvisionFaceID/faceidEventsServer.py` ni Docker service sifatida fon rejimida ishga tushirish mumkin:

```bash
docker compose up -d faceid-events
```

To'xtatish:

```bash
docker compose stop faceid-events
```

Loglar:

```bash
docker compose logs -f faceid-events
```

Default host port `8223`, container ichida esa `8222`.
Kerak bo'lsa `.env` ichida quyidagilarni o'zgartiring:

- `FACEID_EVENTS_HOST_PORT`
- `FACEID_EVENTS_INTERNAL_PORT`
- `FACEID_EVENTS_OUTPUT_FILE`

## Translation usage guide

Project UI supports 3 languages:

- `uz` - Uzbek Latin
- `uz-cyrl` - Uzbek Cyrillic
- `ru` - Russian

### 1. When adding new translatable text

If you add any new user-facing text in models, admin, forms, validators, choices, or settings:

- wrap it with `gettext_lazy` / `_()`
- do not hardcode visible strings directly if they should appear in admin or UI

Example:

```python
from django.utils.translation import gettext_lazy as _

verbose_name = _("Mahkum statusi")
help_text = _("Masalan: Uzoq muddatli uchrashuvda, qidiruvda...")
```

### 2. Model field content translation with `modeltranslation`

Use `gettext_lazy` for labels like:

- `verbose_name`
- `verbose_name_plural`
- `help_text`
- `TextChoices` labels
- admin section titles and descriptions

Use `modeltranslation` for database content fields that must store multiple language values, for example:

- `name`
- `title`
- `description`
- `additional_info`
- `term_text`

Workflow:

1. Add the field to the app's `translation.py`.
2. Run:

```bash
DJANGO_SETTINGS_MODULE=core.settings.develop python manage.py makemigrations
DJANGO_SETTINGS_MODULE=core.settings.develop python manage.py migrate
```

3. If old data already exists, copy current Uzbek Latin values into translation columns:

```bash
DJANGO_SETTINGS_MODULE=core.settings.develop python manage.py update_translation_fields --language uz
```

### 3. Admin and static text translation workflow

After adding or changing any `_()` strings, always run this order:

```bash
DJANGO_SETTINGS_MODULE=core.settings.develop python manage.py makemessages -l uz -l ru -l uz_CYrl --no-location
.venv/bin/python scripts/fill_admin_translations.py
DJANGO_SETTINGS_MODULE=core.settings.develop python manage.py compilemessages
```

Meaning:

1. `makemessages` updates `.po` files from source code.
2. `scripts/fill_admin_translations.py` auto-fills many common admin and system texts for Russian and Uzbek Cyrillic.
3. `compilemessages` builds `.mo` files that Django actually uses at runtime.

### 4. Important language code note

- Django runtime language code: `uz-cyrl`
- locale folder on disk: `locale/uz_Cyrl/`
- `makemessages` command uses: `-l uz_CYrl`

The helper script normalizes this naming automatically if gettext creates uppercase `uz_CYrl`.

### 5. Group (`auth.Group`) translation rule

Admin groups are handled specially.

- `name_uz` is stored in Django's original `Group.name`
- `name_uz_cyrl` and `name_ru` are stored in `GroupTranslation`

So when creating or editing a group in admin:

- fill Uzbek Latin name in `Nomi [uz]`
- fill Uzbek Cyrillic name in `Nomi [uz-cyrl]`
- fill Russian name in `Nomi [ru]`

This is used only for admin display and multilingual management of group names.

### 6. What to do after future changes

If you add any new visible text in code:

```bash
DJANGO_SETTINGS_MODULE=core.settings.develop python manage.py makemessages -l uz -l ru -l uz_CYrl --no-location
.venv/bin/python scripts/fill_admin_translations.py
DJANGO_SETTINGS_MODULE=core.settings.develop python manage.py compilemessages
DJANGO_SETTINGS_MODULE=core.settings.develop python manage.py check
```

If you add a new `modeltranslation` field too, also run:

```bash
DJANGO_SETTINGS_MODULE=core.settings.develop python manage.py makemigrations
DJANGO_SETTINGS_MODULE=core.settings.develop python manage.py migrate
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
