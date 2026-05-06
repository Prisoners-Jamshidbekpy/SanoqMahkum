from .base import *

CORS_ALLOW_ALL_ORIGINS = True

DEBUG = False

# Gunicorn o‘zi statik bermaydi — DAL / admin Select2 uchun collectstatic + WhiteNoise
MIDDLEWARE.insert(1, "whitenoise.middleware.WhiteNoiseMiddleware")

STORAGES = {
    "default": {
        "BACKEND": "django.core.files.storage.FileSystemStorage",
    },
    "staticfiles": {
        "BACKEND": "whitenoise.storage.CompressedStaticFilesStorage",
    },
}
