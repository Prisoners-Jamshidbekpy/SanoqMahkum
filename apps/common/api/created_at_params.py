"""Swagger uchun `created_at` oralig‘i va querysetga qo‘llash."""

from __future__ import annotations

from datetime import datetime, time
from typing import Any

from django.utils import timezone
from django.utils.dateparse import parse_date, parse_datetime
from drf_yasg import openapi

CREATED_AT_RANGE_OPENAPI_PARAMETERS = [
    openapi.Parameter(
        "created_at_after",
        openapi.IN_QUERY,
        type=openapi.TYPE_STRING,
        format=openapi.FORMAT_DATETIME,
        description=(
            "`created_at >=` (ISO 8601, masalan `2026-05-01T00:00:00+05:00` yoki `2026-05-01`)."
        ),
    ),
    openapi.Parameter(
        "created_at_before",
        openapi.IN_QUERY,
        type=openapi.TYPE_STRING,
        format=openapi.FORMAT_DATETIME,
        description="`created_at <=` (ISO 8601; faqat sana bo‘lsa kun oxirigacha).",
    ),
]


def _coerce_bound(value: str, *, end_of_day: bool) -> Any | None:
    raw = (value or "").strip()
    if not raw:
        return None
    dt = parse_datetime(raw)
    if dt is not None:
        if timezone.is_naive(dt):
            dt = timezone.make_aware(dt, timezone.get_current_timezone())
        return dt
    d = parse_date(raw)
    if d is None:
        return None
    dt = datetime.combine(d, time.max if end_of_day else time.min)
    return timezone.make_aware(dt, timezone.get_current_timezone())


def apply_created_at_params(queryset, request) -> Any:
    params = getattr(request, "query_params", request.GET)
    return apply_created_at_from_mapping(queryset, params)


def apply_created_at_from_mapping(queryset, params) -> Any:
    """QueryDict yoki oddiy mapping (`request.query_params`)."""
    after_s = params.get("created_at_after")
    before_s = params.get("created_at_before")
    if after_s:
        dt = _coerce_bound(after_s, end_of_day=False)
        if dt is not None:
            queryset = queryset.filter(created_at__gte=dt)
    if before_s:
        dt = _coerce_bound(before_s, end_of_day=True)
        if dt is not None:
            queryset = queryset.filter(created_at__lte=dt)
    return queryset
