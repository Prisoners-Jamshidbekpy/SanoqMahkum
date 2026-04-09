from django.conf import settings

# from django.db.models import Count, Q, QuerySet
from django.utils.translation import get_language

# from apps.base.choices import Gender
# from apps.prisoners.models import Prisoner

LANGUAGE_FIELD_SUFFIXES = {
    "uz": "uz",
    "uz-cyrl": "uz_cyrl",
    "ru": "ru",
}

SUPPORTED_LANGUAGES = {code for code, _label in settings.LANGUAGES}


def normalize_language_code(language_code: str | None) -> str:
    if language_code in SUPPORTED_LANGUAGES:
        return language_code
    return settings.MODELTRANSLATION_DEFAULT_LANGUAGE


def get_current_language_code() -> str:
    return normalize_language_code(get_language())


def get_translated_field_name(field_name: str, language_code: str | None = None) -> str:
    normalized_language = normalize_language_code(language_code)
    suffix = LANGUAGE_FIELD_SUFFIXES[normalized_language]
    return f"{field_name}_{suffix}"


def get_translated_attr(instance, field_name: str, language_code: str | None = None):
    normalized_language = normalize_language_code(language_code)
    translated_field_name = get_translated_field_name(field_name, normalized_language)
    translated_value = getattr(instance, translated_field_name, None)
    if translated_value:
        return translated_value
    return getattr(instance, field_name, None)
