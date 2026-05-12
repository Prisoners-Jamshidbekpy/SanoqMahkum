from __future__ import annotations

from django.conf import settings
from django.db.models import Count, Prefetch, Q, QuerySet
from django.utils.translation import get_language

from apps.base.choices import Gender
from apps.prisoners.models import Prisoner, Propensity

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


def get_prisoner_list_queryset() -> QuerySet[Prisoner]:
    return (
        Prisoner._default_manager.filter(active_prisoner=True)
        .select_related(
            "region",
            "province",
            "colony",
            "place_object",
            "place_object__object_type",
            "status",
            "disability",
        )
        .prefetch_related(
            Prefetch("propensities", queryset=Propensity.objects.order_by("id")),
        )
        .order_by("-id")
    )


def get_prisoner_summary(queryset: QuerySet[Prisoner]) -> dict[str, int]:
    summary = queryset.aggregate(
        prisoners_count=Count("id"),
        men_count=Count("id", filter=Q(gender=Gender.MALE)),
        women_count=Count("id", filter=Q(gender=Gender.FEMALE)),
    )
    return {key: int(value or 0) for key, value in summary.items()}


def apply_translated_name_filter(
    queryset: QuerySet[Prisoner],
    *,
    relation_path: str,
    value: str,
    language_code: str | None = None,
    field_name: str = "name",
) -> QuerySet[Prisoner]:
    translated_lookup = get_translated_field_name(field_name, language_code)
    return queryset.filter(**{f"{relation_path}__{translated_lookup}__icontains": value})


def apply_reference_filter(
    queryset: QuerySet[Prisoner],
    *,
    relation_path: str,
    value: str,
    language_code: str | None = None,
    field_name: str = "name",
) -> QuerySet[Prisoner]:
    cleaned_value = value.strip()
    if cleaned_value.isdigit():
        return queryset.filter(**{f"{relation_path}_id": int(cleaned_value)})
    return apply_translated_name_filter(
        queryset,
        relation_path=relation_path,
        value=cleaned_value,
        language_code=language_code,
        field_name=field_name,
    )


def apply_prisoner_search(queryset: QuerySet[Prisoner], value: str) -> QuerySet[Prisoner]:
    cleaned_value = value.strip()
    return queryset.filter(
        Q(full_name__icontains=cleaned_value)
        | Q(first_name__icontains=cleaned_value)
        | Q(last_name__icontains=cleaned_value)
        | Q(father_name__icontains=cleaned_value)
        | Q(phone__icontains=cleaned_value)
        | Q(pinfl__icontains=cleaned_value)
        | Q(passport_id__icontains=cleaned_value)
    )
