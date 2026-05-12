from __future__ import annotations

import django_filters
from django.db.models import Q

from apps.cameras.models import HumanDetectionEvent


class HumanDetectionEventFilter(django_filters.FilterSet):
    """Kamera detection eventlari — rolli APIlar bitta filtersetni ishlatadi."""

    search = django_filters.CharFilter(method="filter_search")
    event_type = django_filters.CharFilter(field_name="event_type", lookup_expr="iexact")
    is_simulated = django_filters.BooleanFilter()
    is_read = django_filters.BooleanFilter()
    camera_device = django_filters.NumberFilter()
    region = django_filters.NumberFilter(
        field_name="camera_device__object__colony__province__region_id",
    )
    colony = django_filters.NumberFilter(field_name="camera_device__object__colony_id")
    place_object = django_filters.NumberFilter(field_name="camera_device__object_id")
    timestamp_after = django_filters.IsoDateTimeFilter(field_name="timestamp", lookup_expr="gte")
    timestamp_before = django_filters.IsoDateTimeFilter(field_name="timestamp", lookup_expr="lte")
    created_at_after = django_filters.IsoDateTimeFilter(field_name="created_at", lookup_expr="gte")
    created_at_before = django_filters.IsoDateTimeFilter(field_name="created_at", lookup_expr="lte")

    class Meta:
        model = HumanDetectionEvent
        fields = (
            "search",
            "event_type",
            "is_simulated",
            "is_read",
            "camera_device",
            "region",
            "colony",
            "place_object",
            "timestamp_after",
            "timestamp_before",
            "created_at_after",
            "created_at_before",
        )

    def filter_search(self, queryset, _name, value):
        if not value or not str(value).strip():
            return queryset
        q = str(value).strip()
        return queryset.filter(Q(name__icontains=q) | Q(description__icontains=q))
