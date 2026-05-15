import django_filters

from apps.prisoners.api.v1.GUINDash.services import (
    apply_prisoner_search,
    apply_reference_filter,
    apply_translated_name_filter,
    get_current_language_code,
)
from apps.prisoners.models import Prisoner


class PrisonerFilter(django_filters.FilterSet):
    search = django_filters.CharFilter(method="filter_search")
    region = django_filters.CharFilter(method="filter_region")
    province = django_filters.CharFilter(method="filter_province")
    colony = django_filters.CharFilter(method="filter_colony")
    object_type = django_filters.CharFilter(method="filter_object_type")
    place_object = django_filters.CharFilter(method="filter_place_object")
    status = django_filters.CharFilter(method="filter_status")
    propensity = django_filters.CharFilter(method="filter_propensity")
    has_propensity = django_filters.BooleanFilter(method="filter_has_propensity")
    disease = django_filters.CharFilter(method="filter_disease")
    has_disease = django_filters.BooleanFilter(method="filter_has_disease")
    gender = django_filters.CharFilter(field_name="gender")
    danger_level = django_filters.CharFilter(field_name="danger_level")
    smena = django_filters.CharFilter(field_name="smena")
    active_prisoner = django_filters.BooleanFilter(field_name="active_prisoner")
    created_at_after = django_filters.IsoDateTimeFilter(field_name="created_at", lookup_expr="gte")
    created_at_before = django_filters.IsoDateTimeFilter(field_name="created_at", lookup_expr="lte")

    class Meta:
        model = Prisoner
        fields = (
            "search",
            "region",
            "province",
            "colony",
            "object_type",
            "place_object",
            "status",
            "propensity",
            "has_propensity",
            "disease",
            "has_disease",
            "gender",
            "danger_level",
            "smena",
            "active_prisoner",
            "created_at_after",
            "created_at_before",
        )

    def filter_search(self, queryset, _name, value):
        return apply_prisoner_search(queryset, value)

    def filter_region(self, queryset, _name, value):
        return apply_reference_filter(
            queryset,
            relation_path="region",
            value=value,
            language_code=get_current_language_code(),
        )

    def filter_province(self, queryset, _name, value):
        return apply_reference_filter(
            queryset,
            relation_path="province",
            value=value,
            language_code=get_current_language_code(),
        )

    def filter_colony(self, queryset, _name, value):
        return apply_reference_filter(
            queryset,
            relation_path="colony",
            value=value,
            language_code=get_current_language_code(),
        )

    def filter_object_type(self, queryset, _name, value):
        return apply_reference_filter(
            queryset,
            relation_path="place_object__object_type",
            value=value,
            language_code=get_current_language_code(),
        )

    def filter_place_object(self, queryset, _name, value):
        return apply_reference_filter(
            queryset,
            relation_path="place_object",
            value=value,
            language_code=get_current_language_code(),
        )

    def filter_status(self, queryset, _name, value):
        return apply_reference_filter(
            queryset,
            relation_path="status",
            value=value,
            language_code=get_current_language_code(),
        )

    def filter_propensity(self, queryset, _name, value):
        cleaned_value = (value or "").strip()
        if not cleaned_value:
            return queryset
        language_code = get_current_language_code()
        if cleaned_value.isdigit():
            return queryset.filter(propensities__id=int(cleaned_value)).distinct()
        return apply_translated_name_filter(
            queryset,
            relation_path="propensities",
            value=cleaned_value,
            language_code=language_code,
            field_name="name",
        ).distinct()

    def filter_has_propensity(self, queryset, _name, value):
        if value is None:
            return queryset
        if value:
            return queryset.filter(propensities__isnull=False).distinct()
        return queryset.filter(propensities__isnull=True)

    def filter_disease(self, queryset, _name, value):
        cleaned_value = (value or "").strip()
        if not cleaned_value:
            return queryset
        language_code = get_current_language_code()
        if cleaned_value.isdigit():
            return queryset.filter(diseases__id=int(cleaned_value)).distinct()
        return apply_translated_name_filter(
            queryset,
            relation_path="diseases",
            value=cleaned_value,
            language_code=language_code,
            field_name="name",
        ).distinct()

    def filter_has_disease(self, queryset, _name, value):
        if value is None:
            return queryset
        if value:
            return queryset.filter(diseases__isnull=False).distinct()
        return queryset.filter(diseases__isnull=True)
