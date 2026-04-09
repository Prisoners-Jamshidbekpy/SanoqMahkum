from __future__ import annotations

from django.conf import settings

from apps.common.models import Colony, Object, ObjectType, Province, Region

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


def serialize_reference(instance, *, language_code: str | None = None) -> dict:
    data = {
        "id": instance.id,
        "name": get_translated_attr(instance, "name", language_code),
    }
    if hasattr(instance, "unique_id"):
        data["unique_id"] = instance.unique_id
    if isinstance(instance, Region):
        data["guin"] = instance.guin
    if isinstance(instance, Province):
        data["region_id"] = instance.region_id
    if isinstance(instance, Colony):
        data["province_id"] = instance.province_id
        data["region_id"] = instance.province.region_id
    if isinstance(instance, Object):
        data["colony_id"] = instance.colony_id
        data["province_id"] = instance.colony.province_id
        data["region_id"] = instance.colony.province.region_id
        data["capacity"] = instance.capacity
        data["object_type"] = serialize_reference(
            instance.object_type,
            language_code=language_code,
        )
    return data


def get_region_queryset():
    return Region._default_manager.order_by("id")


def get_province_queryset():
    return Province._default_manager.select_related("region").order_by("id")


def get_colony_queryset():
    return Colony._default_manager.select_related("province", "province__region").order_by("id")


def get_object_type_queryset():
    return ObjectType._default_manager.order_by("id")


def get_object_queryset():
    return Object._default_manager.select_related(
        "colony",
        "colony__province",
        "colony__province__region",
        "object_type",
    ).order_by("id")


def build_region_detail(region: Region, *, language_code: str | None = None) -> dict:
    return {
        **serialize_reference(region, language_code=language_code),
        "addition_info": get_translated_attr(region, "addition_info", language_code),
        "provinces": [
            serialize_reference(province, language_code=language_code)
            for province in region.provinces.order_by("id")
        ],
    }


def build_province_detail(province: Province, *, language_code: str | None = None) -> dict:
    return {
        **serialize_reference(province, language_code=language_code),
        "addition_info": get_translated_attr(province, "addition_info", language_code),
        "region": serialize_reference(province.region, language_code=language_code),
        "colonies": [
            serialize_reference(colony, language_code=language_code)
            for colony in province.colonies.order_by("id")
        ],
    }


def build_colony_detail(colony: Colony, *, language_code: str | None = None) -> dict:
    return {
        **serialize_reference(colony, language_code=language_code),
        "addition_info": get_translated_attr(colony, "addition_info", language_code),
        "province": serialize_reference(colony.province, language_code=language_code),
        "objects": [
            serialize_reference(obj, language_code=language_code)
            for obj in colony.objects.select_related("object_type").order_by("id")
        ],
    }


def build_object_type_detail(
    object_type: ObjectType,
    *,
    language_code: str | None = None,
) -> dict:
    return {
        **serialize_reference(object_type, language_code=language_code),
        "addition_info": get_translated_attr(object_type, "addition_info", language_code),
        "objects": [
            serialize_reference(obj, language_code=language_code)
            for obj in object_type.objects.select_related(
                "colony",
                "colony__province",
                "colony__province__region",
            ).order_by("id")
        ],
    }


def build_object_detail(obj: Object, *, language_code: str | None = None) -> dict:
    return {
        **serialize_reference(obj, language_code=language_code),
        "addition_info": get_translated_attr(obj, "addition_info", language_code),
        "colony": serialize_reference(obj.colony, language_code=language_code),
        "object_type": serialize_reference(obj.object_type, language_code=language_code),
    }


__all__ = [
    "build_colony_detail",
    "build_object_detail",
    "build_object_type_detail",
    "build_province_detail",
    "build_region_detail",
    "get_colony_queryset",
    "get_object_queryset",
    "get_object_type_queryset",
    "get_province_queryset",
    "get_region_queryset",
    "normalize_language_code",
    "serialize_reference",
]
