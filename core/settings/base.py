from __future__ import annotations

import os
from pathlib import Path
from urllib.parse import urlsplit

import dj_database_url
from django.conf.locale import LANG_INFO
from django.utils.translation import gettext_lazy as _

from core.jazzmin_conf import JAZZMIN_SETTINGS as _JAZZMIN_SETTINGS
from core.jazzmin_conf import JAZZMIN_UI_TWEAKS as _JAZZMIN_UI_TWEAKS
from core.jwt_conf import SIMPLE_JWT as _SIMPLE_JWT

BASE_DIR = Path(__file__).resolve().parents[2]


def _env_flag(name: str, default: bool = False) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _env_int(name: str, default: int) -> int:
    raw = os.getenv(name)
    if raw is None or str(raw).strip() == "":
        return default
    try:
        return int(raw)
    except ValueError:
        return default


LANG_INFO["uz-cyrl"] = {
    **LANG_INFO["uz"],
    "code": "uz-cyrl",
    "name": "Uzbek (Cyrillic)",
    "name_local": "Ўзбекча",
}

SECRET_KEY = os.getenv("SECRET_KEY") or "django-insecure-change-me"


# Allowed hosts and CSRF trusted origins
def _split_csv_env(name: str, default: str = "") -> list[str]:
    return [item.strip() for item in os.getenv(name, default).split(",") if item.strip()]


def _trusted_origins_from_hosts(hosts: list[str]) -> list[str]:
    origins: list[str] = []
    for host in hosts:
        if host == "*" or not host:
            continue

        if "://" in host:
            parsed = urlsplit(host)
            if parsed.scheme and parsed.netloc:
                origins.append(f"{parsed.scheme}://{parsed.netloc}")
            continue

        normalized_host = host.lstrip(".")
        origins.append(f"https://{normalized_host}")
        origins.append(f"http://{normalized_host}")

    return list(dict.fromkeys(origins))


ALLOWED_HOSTS = _split_csv_env("ALLOWED_HOSTS", "*")
CSRF_TRUSTED_ORIGINS = _split_csv_env("CSRF_TRUSTED_ORIGINS")
if not CSRF_TRUSTED_ORIGINS:
    CSRF_TRUSTED_ORIGINS = _trusted_origins_from_hosts(ALLOWED_HOSTS)

SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
USE_X_FORWARDED_HOST = True

JAZZMIN_SETTINGS = _JAZZMIN_SETTINGS
JAZZMIN_UI_TWEAKS = _JAZZMIN_UI_TWEAKS
SIMPLE_JWT = {
    **_SIMPLE_JWT,
    # Always keep a real string signing key (dev-safe fallback is covered by SECRET_KEY).
    "SIGNING_KEY": os.getenv("JWT_SIGNING_KEY") or SECRET_KEY,
}

DEFAULT_APPS = [
    "jazzmin",
    "modeltranslation",
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
]

MODULE_APPS = [
    "rest_framework",
    "rest_framework_simplejwt",
    "rest_framework_simplejwt.token_blacklist",
    "rosetta",
    "drf_yasg",
    "corsheaders",
    "django_celery_beat",
    "django_filters",
    "dal",
    "dal_select2",
]

if _env_flag("ENABLE_QUERY_COUNTER", default=False):
    MODULE_APPS.append("query_counter")

PROJECT_APPS = [
    "apps.base",
    "apps.prisoners",
    "apps.employes",
    "apps.common",
    "apps.attendance",
    "apps.attendance_camera",
    "apps.cameras",
    "apps.inspektor",
    "apps.live_camera",
]

INSTALLED_APPS = DEFAULT_APPS + MODULE_APPS + PROJECT_APPS

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.locale.LocaleMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

if _env_flag("ENABLE_QUERY_COUNTER", default=False):
    MIDDLEWARE.append("query_counter.middleware.DjangoQueryCounterMiddleware")

QUERY_COUNTER = {
    "DQC_SLOWEST_COUNT": 5,
    "DQC_TABULATE_FMT": "pretty",
    "DQC_SLOW_THRESHOLD": int(os.getenv("DQC_SLOW_THRESHOLD", "1")),
    "DQC_INDENT_SQL": True,
    "DQC_PYGMENTS_STYLE": "tango",
    "DQC_PRINT_ALL_QUERIES": _env_flag("DQC_PRINT_ALL_QUERIES", default=False),
    "DQC_DETECT_DUPLICATES": _env_flag("DQC_DETECT_DUPLICATES", default=False),
    "DQC_DUPLICATE_COLOR": "red",
    "DQC_COUNT_QTY_MAP": {
        5: "green",
        10: "white",
        20: "yellow",
        30: "red",
    },
}

ROOT_URLCONF = "core.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.template.context_processors.i18n",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "core.wsgi.application"
ASGI_APPLICATION = "core.asgi.application"

DATABASES = {
    "default": dj_database_url.config(
        default=os.environ.get("DATABASE_URL") or f"sqlite:///{BASE_DIR / 'db.sqlite3'}",
        conn_max_age=600,
        conn_health_checks=True,
    )
}

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "uz"

LANGUAGES = [
    ("uz", _("O'zbekcha")),
    ("uz-cyrl", _("Ўзбекча")),
    ("ru", _("Русский")),
]

USE_I18N = True

MODELTRANSLATION_DEFAULT_LANGUAGE = "uz"
MODELTRANSLATION_LANGUAGES = ("uz", "uz-cyrl", "ru")
LOCALE_PATHS = [BASE_DIR / "locale"]

TIME_ZONE = "Asia/Tashkent"
USE_TZ = True

STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STATICFILES_DIRS = [BASE_DIR / "static"]

MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"

# Admin multipart (mahkum rasmi / FaceID): default 2.5 MiB yetmay qoladi → RequestDataTooBig yoki
# oldindan proxy (nginx default `client_max_body_size 1m`) → 413.
# Ishlab chiqarishda nginx/apache limitini ham oshiring: `nginx/client_max_body_size.conf.example`.
_UPLOAD_MAX_BYTES_DEFAULT = 25 * 1024 * 1024
DATA_UPLOAD_MAX_MEMORY_SIZE = _env_int(
    "DATA_UPLOAD_MAX_MEMORY_SIZE",
    _UPLOAD_MAX_BYTES_DEFAULT,
)
FILE_UPLOAD_MAX_MEMORY_SIZE = _env_int(
    "FILE_UPLOAD_MAX_MEMORY_SIZE",
    _UPLOAD_MAX_BYTES_DEFAULT,
)

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": ("core.authentication.SwaggerFriendlyJWTAuthentication",),
    "DEFAULT_FILTER_BACKENDS": ("django_filters.rest_framework.DjangoFilterBackend",),
    "DEFAULT_RENDERER_CLASSES": (
        "rest_framework.renderers.JSONRenderer",
        "rest_framework.renderers.BrowsableAPIRenderer",
    ),
    "DEFAULT_PERMISSION_CLASSES": ("rest_framework.permissions.IsAuthenticated",),
    "DEFAULT_PAGINATION_CLASS": "rest_framework.pagination.LimitOffsetPagination",
    "PAGE_SIZE": 10,
}

SWAGGER_SETTINGS = {
    "USE_SESSION_AUTH": False,
    "PERSIST_AUTH": True,
    "SECURITY_DEFINITIONS": {
        "Bearer": {
            "type": "apiKey",
            "name": "Authorization",
            "in": "header",
            "description": "JWT authorization header. Example: `Bearer <access_token>`",
        }
    },
}

CELERY_BROKER_URL = os.getenv("CELERY_BROKER_URL")
CELERY_RESULT_BACKEND = os.getenv("CELERY_RESULT_BACKEND")
CELERY_WORKER_PREFETCH_MULTIPLIER = _env_int("CELERY_WORKER_PREFETCH_MULTIPLIER", 1)
CELERY_WORKER_MAX_TASKS_PER_CHILD = _env_int("CELERY_WORKER_MAX_TASKS_PER_CHILD", 200)
CELERY_BROKER_POOL_LIMIT = _env_int("CELERY_BROKER_POOL_LIMIT", 10)
CELERY_TASK_TRACK_STARTED = _env_flag("CELERY_TASK_TRACK_STARTED", default=False)

AUTH_USER_MODEL = "employes.Employe"

INTEGRATION = False
