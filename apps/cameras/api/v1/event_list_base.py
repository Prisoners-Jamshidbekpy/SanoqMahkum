from __future__ import annotations

from typing import ClassVar

from django.utils.translation import activate
from django_filters.rest_framework import DjangoFilterBackend
from drf_yasg import openapi
from rest_framework import generics

from apps.cameras.filters import HumanDetectionEventFilter
from apps.cameras.services import (
    get_human_detection_event_list_queryset,
    scope_human_detection_events_for_user,
)
from apps.common.api.v1.GuinDashboard.services import normalize_language_code

from .event_serializers import HumanDetectionEventListSerializer

EVENT_LIST_FILTER_PARAMETERS = [
    openapi.Parameter("lang", openapi.IN_QUERY, type=openapi.TYPE_STRING),
    openapi.Parameter("search", openapi.IN_QUERY, type=openapi.TYPE_STRING),
    openapi.Parameter("event_type", openapi.IN_QUERY, type=openapi.TYPE_STRING),
    openapi.Parameter("is_simulated", openapi.IN_QUERY, type=openapi.TYPE_BOOLEAN),
    openapi.Parameter("is_read", openapi.IN_QUERY, type=openapi.TYPE_BOOLEAN),
    openapi.Parameter("camera_device", openapi.IN_QUERY, type=openapi.TYPE_INTEGER),
    openapi.Parameter("region", openapi.IN_QUERY, type=openapi.TYPE_INTEGER),
    openapi.Parameter("colony", openapi.IN_QUERY, type=openapi.TYPE_INTEGER),
    openapi.Parameter("place_object", openapi.IN_QUERY, type=openapi.TYPE_INTEGER),
    openapi.Parameter(
        "timestamp_after",
        openapi.IN_QUERY,
        type=openapi.TYPE_STRING,
        format=openapi.FORMAT_DATETIME,
    ),
    openapi.Parameter(
        "timestamp_before",
        openapi.IN_QUERY,
        type=openapi.TYPE_STRING,
        format=openapi.FORMAT_DATETIME,
    ),
    openapi.Parameter(
        "created_at_after",
        openapi.IN_QUERY,
        type=openapi.TYPE_STRING,
        format=openapi.FORMAT_DATETIME,
    ),
    openapi.Parameter(
        "created_at_before",
        openapi.IN_QUERY,
        type=openapi.TYPE_STRING,
        format=openapi.FORMAT_DATETIME,
    ),
    openapi.Parameter("limit", openapi.IN_QUERY, type=openapi.TYPE_INTEGER),
    openapi.Parameter("offset", openapi.IN_QUERY, type=openapi.TYPE_INTEGER),
]

MINTAQA_EVENT_LIST_PARAMETERS = [
    p for p in EVENT_LIST_FILTER_PARAMETERS if getattr(p, "name", None) != "region"
]
MANZIL_KOLONIYA_EVENT_LIST_PARAMETERS = [
    p for p in EVENT_LIST_FILTER_PARAMETERS if getattr(p, "name", None) not in {"region", "colony"}
]
OBJECT_EVENT_LIST_PARAMETERS = [
    p
    for p in EVENT_LIST_FILTER_PARAMETERS
    if getattr(p, "name", None) not in {"region", "colony", "place_object"}
]


class EventListLanguageMixin:
    language_query_param = "lang"

    def initial(self, request, *args, **kwargs):
        requested_language = request.query_params.get(self.language_query_param)
        language_code = normalize_language_code(requested_language or request.LANGUAGE_CODE)
        activate(language_code)
        request.LANGUAGE_CODE = language_code
        return super().initial(request, *args, **kwargs)


class BaseHumanDetectionEventListAPIView(EventListLanguageMixin, generics.ListAPIView):
    filter_backends: ClassVar = [DjangoFilterBackend]
    filterset_class = HumanDetectionEventFilter
    serializer_class = HumanDetectionEventListSerializer

    def get_queryset(self):
        return scope_human_detection_events_for_user(
            get_human_detection_event_list_queryset(),
            self.request.user,
        )

    def get_serializer_context(self):
        ctx = super().get_serializer_context()
        ctx["request"] = self.request
        return ctx
