from django.conf import settings
from django.db.models import Count, Q

# from django.db.models import Count, Q, QuerySet
from django.utils.translation import get_language

from apps.base.choices import Gender
from apps.common.models import ObjectType
from apps.prisoners.models import Disability, Disease, PrisonerStatus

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


def get_status_breakdown(queryset, language_code: str | None = None) -> list[dict]:
    normalized_language = normalize_language_code(language_code)
    grouped_rows = list(
        queryset.exclude(status_id__isnull=True)
        .values("status_id")
        .annotate(
            total_count=Count("id"),
            male_count=Count("id", filter=Q(gender=Gender.MALE)),
            female_count=Count("id", filter=Q(gender=Gender.FEMALE)),
        )
        .order_by("-total_count", "status_id")
    )
    statuses = PrisonerStatus._default_manager.in_bulk([row["status_id"] for row in grouped_rows])

    return [
        {
            "status": {
                "id": row["status_id"],
                "name": get_translated_attr(
                    statuses.get(row["status_id"]),
                    "name",
                    normalized_language,
                ),
            }
            if statuses.get(row["status_id"])
            else None,
            "male_count": int(row["male_count"] or 0),
            "female_count": int(row["female_count"] or 0),
            "total_count": int(row["total_count"] or 0),
        }
        for row in grouped_rows
    ]


def get_object_type_breakdown(queryset, language_code: str | None = None) -> list[dict]:
    normalized_language = normalize_language_code(language_code)
    grouped_rows = list(
        queryset.exclude(place_object__object_type_id__isnull=True)
        .values("place_object__object_type_id")
        .annotate(
            total_count=Count("id"),
            male_count=Count("id", filter=Q(gender=Gender.MALE)),
            female_count=Count("id", filter=Q(gender=Gender.FEMALE)),
        )
        .order_by("-total_count", "place_object__object_type_id")
    )
    object_types = ObjectType._default_manager.in_bulk(
        [row["place_object__object_type_id"] for row in grouped_rows]
    )

    return [
        {
            "object_type": {
                "id": row["place_object__object_type_id"],
                "name": get_translated_attr(
                    object_types.get(row["place_object__object_type_id"]),
                    "name",
                    normalized_language,
                ),
            }
            if object_types.get(row["place_object__object_type_id"])
            else None,
            "male_count": int(row["male_count"] or 0),
            "female_count": int(row["female_count"] or 0),
            "total_count": int(row["total_count"] or 0),
        }
        for row in grouped_rows
    ]


def get_disease_breakdown(queryset, language_code: str | None = None) -> list[dict]:
    normalized_language = normalize_language_code(language_code)
    grouped_rows = list(
        queryset.exclude(diseases__id__isnull=True)
        .values("diseases__id")
        .annotate(
            total_count=Count("id", distinct=True),
            male_count=Count("id", filter=Q(gender=Gender.MALE), distinct=True),
            female_count=Count("id", filter=Q(gender=Gender.FEMALE), distinct=True),
        )
        .order_by("-total_count", "diseases__id")
    )
    diseases = Disease._default_manager.in_bulk([row["diseases__id"] for row in grouped_rows])

    return [
        {
            "disease": {
                "id": row["diseases__id"],
                "name": get_translated_attr(
                    diseases.get(row["diseases__id"]),
                    "name",
                    normalized_language,
                ),
            }
            if diseases.get(row["diseases__id"])
            else None,
            "male_count": int(row["male_count"] or 0),
            "female_count": int(row["female_count"] or 0),
            "total_count": int(row["total_count"] or 0),
        }
        for row in grouped_rows
    ]


def get_disability_breakdown(queryset, language_code: str | None = None) -> list[dict]:
    normalized_language = normalize_language_code(language_code)
    grouped_rows = list(
        queryset.exclude(disability_id__isnull=True)
        .values("disability_id")
        .annotate(
            total_count=Count("id"),
            male_count=Count("id", filter=Q(gender=Gender.MALE)),
            female_count=Count("id", filter=Q(gender=Gender.FEMALE)),
        )
        .order_by("-total_count", "disability_id")
    )
    disabilities = Disability._default_manager.in_bulk(
        [row["disability_id"] for row in grouped_rows]
    )

    return [
        {
            "disability": {
                "id": row["disability_id"],
                "name": get_translated_attr(
                    disabilities.get(row["disability_id"]),
                    "type_name",
                    normalized_language,
                ),
            }
            if disabilities.get(row["disability_id"])
            else None,
            "male_count": int(row["male_count"] or 0),
            "female_count": int(row["female_count"] or 0),
            "total_count": int(row["total_count"] or 0),
        }
        for row in grouped_rows
    ]
