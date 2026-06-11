from typing import ClassVar

from django.utils.translation import gettext_lazy as _
from drf_yasg import openapi
from drf_yasg.utils import swagger_auto_schema
from rest_framework.pagination import LimitOffsetPagination
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.attendance.dashboard_services import (
    get_object_level_dashboard,
    get_prisoner_level_dashboard,
)
from apps.common.api.created_at_params import CREATED_AT_RANGE_OPENAPI_PARAMETERS

_REFERENCE_SCHEMA = openapi.Schema(
    type=openapi.TYPE_OBJECT,
    description=_("Viloyat / koloniya / obyekt bo‘yicha qisqa ma’lumot (serialize_reference)."),
    properties={
        "id": openapi.Schema(type=openapi.TYPE_INTEGER),
        "name": openapi.Schema(type=openapi.TYPE_STRING),
        "unique_id": openapi.Schema(type=openapi.TYPE_INTEGER, **{"x_nullable": True}),
        "guin": openapi.Schema(type=openapi.TYPE_STRING),
        "region_id": openapi.Schema(type=openapi.TYPE_INTEGER),
        "province_id": openapi.Schema(type=openapi.TYPE_INTEGER),
        "colony_id": openapi.Schema(type=openapi.TYPE_INTEGER),
        "capacity": openapi.Schema(type=openapi.TYPE_INTEGER),
        "object_type": openapi.Schema(
            type=openapi.TYPE_OBJECT,
            description=_("Faqat obyekt (Object) uchun — bog‘langan ObjectType."),
            properties={
                "id": openapi.Schema(type=openapi.TYPE_INTEGER),
                "name": openapi.Schema(type=openapi.TYPE_STRING),
                "unique_id": openapi.Schema(type=openapi.TYPE_INTEGER, **{"x_nullable": True}),
            },
        ),
    },
)

_ATTENDANCE_TIME_SCHEMA = openapi.Schema(
    type=openapi.TYPE_OBJECT,
    required=[
        "id",
        "starts_at",
        "ends_at",
        "status",
        "time_type",
        "emergency_check",
        "requirement_check",
    ],
    properties={
        "id": openapi.Schema(type=openapi.TYPE_INTEGER),
        "starts_at": openapi.Schema(type=openapi.TYPE_STRING, format=openapi.FORMAT_DATETIME),
        "ends_at": openapi.Schema(type=openapi.TYPE_STRING, format=openapi.FORMAT_DATETIME),
        "status": openapi.Schema(
            type=openapi.TYPE_STRING,
            description=_("scheduled | active | finished | canceled"),
        ),
        "time_type": openapi.Schema(
            type=openapi.TYPE_STRING,
            description=_("day | night"),
        ),
        "emergency_check": openapi.Schema(
            type=openapi.TYPE_BOOLEAN,
            description=_("AttendenceTimeSlot: favqulodda sanoqmi."),
        ),
        "requirement_check": openapi.Schema(
            type=openapi.TYPE_BOOLEAN,
            description=_("AttendenceTimeSlot: majburiy sanoqmi."),
        ),
    },
)

_OBJECT_LEVEL_ITEM_SCHEMA = openapi.Schema(
    type=openapi.TYPE_OBJECT,
    properties={
        "attendance_time_id": openapi.Schema(type=openapi.TYPE_INTEGER),
        "attendance_time": _ATTENDANCE_TIME_SCHEMA,
        "display_status": openapi.Schema(
            type=openapi.TYPE_STRING,
            description=_("Frontend monitor holati: active | finished"),
        ),
        "status_label": openapi.Schema(type=openapi.TYPE_STRING),
        "date": openapi.Schema(type=openapi.TYPE_STRING, format="date"),
        "time_range": openapi.Schema(type=openapi.TYPE_STRING),
        "region": _REFERENCE_SCHEMA,
        "colony": _REFERENCE_SCHEMA,
        "object": _REFERENCE_SCHEMA,
        "region_name": openapi.Schema(type=openapi.TYPE_STRING),
        "province_name": openapi.Schema(type=openapi.TYPE_STRING),
        "colony_name": openapi.Schema(type=openapi.TYPE_STRING),
        "object_name": openapi.Schema(type=openapi.TYPE_STRING),
        "attendance_object_id": openapi.Schema(type=openapi.TYPE_INTEGER),
        "total_prisoners": openapi.Schema(type=openapi.TYPE_INTEGER),
        "present_count": openapi.Schema(type=openapi.TYPE_INTEGER),
        "pending_count": openapi.Schema(type=openapi.TYPE_INTEGER),
        "missed_count": openapi.Schema(type=openapi.TYPE_INTEGER),
        "progress_percentage": openapi.Schema(
            type=openapi.TYPE_NUMBER, format=openapi.FORMAT_FLOAT
        ),
        "progress_text": openapi.Schema(type=openapi.TYPE_STRING),
    },
)

_OBJECT_LEVEL_RESPONSE_SCHEMA = openapi.Schema(
    type=openapi.TYPE_OBJECT,
    required=["count", "items"],
    properties={
        "count": openapi.Schema(type=openapi.TYPE_INTEGER),
        "next": openapi.Schema(type=openapi.TYPE_STRING, **{"x_nullable": True}),
        "previous": openapi.Schema(type=openapi.TYPE_STRING, **{"x_nullable": True}),
        "limit": openapi.Schema(type=openapi.TYPE_INTEGER),
        "offset": openapi.Schema(type=openapi.TYPE_INTEGER),
        "summary": openapi.Schema(
            type=openapi.TYPE_OBJECT,
            properties={
                "active_sessions_count": openapi.Schema(type=openapi.TYPE_INTEGER),
                "finished_sessions_count": openapi.Schema(type=openapi.TYPE_INTEGER),
            },
        ),
        "items": openapi.Schema(type=openapi.TYPE_ARRAY, items=_OBJECT_LEVEL_ITEM_SCHEMA),
    },
)

_OBJECT_LEVEL_EXAMPLE = {
    "count": 1,
    "next": None,
    "previous": None,
    "limit": 20,
    "offset": 0,
    "summary": {
        "active_sessions_count": 1,
        "finished_sessions_count": 0,
    },
    "items": [
        {
            "attendance_time_id": 42,
            "attendance_time": {
                "id": 42,
                "starts_at": "2026-04-24T08:00:00+05:00",
                "ends_at": "2026-04-24T20:00:00+05:00",
                "status": "active",
                "time_type": "day",
                "emergency_check": False,
                "requirement_check": False,
            },
            "display_status": "active",
            "status_label": "Faol",
            "date": "2026-04-24",
            "time_range": "08:00-20:00",
            "region": {
                "id": 1,
                "name": "Toshkent viloyati",
                "unique_id": 101,
                "guin": "26",
            },
            "colony": {
                "id": 2,
                "name": "Namuna koloniyasi",
                "unique_id": 202,
                "region_id": 1,
                "province_id": 3,
            },
            "object": {
                "id": 5,
                "name": "Ishlab chiqarish sexi",
                "unique_id": 305,
                "region_id": 1,
                "province_id": 3,
                "colony_id": 2,
                "capacity": 200,
                "object_type": {"id": 9, "name": "Ish sexi", "unique_id": None},
            },
            "region_name": "Toshkent viloyati",
            "province_name": "Toshkent shahri",
            "colony_name": "Namuna koloniyasi",
            "object_name": "Ishlab chiqarish sexi",
            "attendance_object_id": 17,
            "total_prisoners": 120,
            "present_count": 80,
            "pending_count": 35,
            "missed_count": 5,
            "progress_percentage": 66.67,
            "progress_text": "80/120",
        }
    ],
}

_PRISONER_LEVEL_ITEM_SCHEMA = openapi.Schema(
    type=openapi.TYPE_OBJECT,
    properties={
        "attendance_time_id": openapi.Schema(type=openapi.TYPE_INTEGER),
        "attendance_time": _ATTENDANCE_TIME_SCHEMA,
        "display_status": openapi.Schema(
            type=openapi.TYPE_STRING,
            description=_("Frontend monitor holati: active | finished"),
        ),
        "status_label": openapi.Schema(type=openapi.TYPE_STRING),
        "date": openapi.Schema(type=openapi.TYPE_STRING, format="date"),
        "time_range": openapi.Schema(type=openapi.TYPE_STRING),
        "attendance_object_id": openapi.Schema(type=openapi.TYPE_INTEGER),
        "attendance_prisoner_id": openapi.Schema(type=openapi.TYPE_INTEGER),
        "region": _REFERENCE_SCHEMA,
        "colony": _REFERENCE_SCHEMA,
        "object": _REFERENCE_SCHEMA,
        "region_name": openapi.Schema(type=openapi.TYPE_STRING),
        "province_name": openapi.Schema(type=openapi.TYPE_STRING),
        "colony_name": openapi.Schema(type=openapi.TYPE_STRING),
        "object_name": openapi.Schema(type=openapi.TYPE_STRING),
        "prisoner": openapi.Schema(
            type=openapi.TYPE_OBJECT,
            properties={
                "id": openapi.Schema(type=openapi.TYPE_INTEGER),
                "full_name": openapi.Schema(type=openapi.TYPE_STRING),
                "face_employee_no": openapi.Schema(
                    type=openapi.TYPE_STRING,
                    **{"x_nullable": True},
                ),
            },
        ),
        "result_status": openapi.Schema(
            type=openapi.TYPE_STRING,
            description=_("present | missed | pending"),
        ),
        "recorded_at": openapi.Schema(
            type=openapi.TYPE_STRING,
            format=openapi.FORMAT_DATETIME,
            **{"x_nullable": True},
        ),
    },
)

_PRISONER_LEVEL_RESPONSE_SCHEMA = openapi.Schema(
    type=openapi.TYPE_OBJECT,
    required=["count", "items"],
    properties={
        "count": openapi.Schema(type=openapi.TYPE_INTEGER),
        "next": openapi.Schema(type=openapi.TYPE_STRING, **{"x_nullable": True}),
        "previous": openapi.Schema(type=openapi.TYPE_STRING, **{"x_nullable": True}),
        "limit": openapi.Schema(type=openapi.TYPE_INTEGER),
        "offset": openapi.Schema(type=openapi.TYPE_INTEGER),
        "items": openapi.Schema(type=openapi.TYPE_ARRAY, items=_PRISONER_LEVEL_ITEM_SCHEMA),
    },
)

_PRISONER_LEVEL_EXAMPLE = {
    "count": 1,
    "next": None,
    "previous": None,
    "limit": 20,
    "offset": 0,
    "items": [
        {
            "attendance_time_id": 42,
            "attendance_time": {
                "id": 42,
                "starts_at": "2026-04-24T08:00:00+05:00",
                "ends_at": "2026-04-24T20:00:00+05:00",
                "status": "active",
                "time_type": "day",
                "emergency_check": False,
                "requirement_check": False,
            },
            "display_status": "active",
            "status_label": "Faol",
            "date": "2026-04-24",
            "time_range": "08:00-20:00",
            "attendance_object_id": 17,
            "attendance_prisoner_id": 211,
            "region": {
                "id": 1,
                "name": "Toshkent viloyati",
                "unique_id": 101,
                "guin": "26",
            },
            "colony": {
                "id": 2,
                "name": "Namuna koloniyasi",
                "unique_id": 202,
                "region_id": 1,
                "province_id": 3,
            },
            "object": {
                "id": 5,
                "name": "Ishlab chiqarish sexi",
                "unique_id": 305,
                "region_id": 1,
                "province_id": 3,
                "colony_id": 2,
                "capacity": 200,
                "object_type": {"id": 9, "name": "Ish sexi"},
            },
            "region_name": "Toshkent viloyati",
            "province_name": "Toshkent shahri",
            "colony_name": "Namuna koloniyasi",
            "object_name": "Ishlab chiqarish sexi",
            "prisoner": {
                "id": 1001,
                "full_name": "Karimov Sardor Akmalovich",
                "face_employee_no": "FACE-9f3c2a",
            },
            "result_status": "present",
            "recorded_at": "2026-04-24T09:15:22+05:00",
        }
    ],
}

OBJECT_LEVEL_PARAMETERS = [
    openapi.Parameter("lang", openapi.IN_QUERY, type=openapi.TYPE_STRING),
    openapi.Parameter("attendance_time", openapi.IN_QUERY, type=openapi.TYPE_INTEGER),
    openapi.Parameter("date", openapi.IN_QUERY, type=openapi.TYPE_STRING, format="date"),
    openapi.Parameter("region", openapi.IN_QUERY, type=openapi.TYPE_INTEGER),
    openapi.Parameter("colony", openapi.IN_QUERY, type=openapi.TYPE_INTEGER),
    openapi.Parameter("object", openapi.IN_QUERY, type=openapi.TYPE_INTEGER),
    openapi.Parameter(
        "limit",
        openapi.IN_QUERY,
        type=openapi.TYPE_INTEGER,
        description=_("Pagination limiti. Default: 20."),
    ),
    openapi.Parameter(
        "offset",
        openapi.IN_QUERY,
        type=openapi.TYPE_INTEGER,
        description=_("Pagination offseti. Default: 0."),
    ),
    openapi.Parameter(
        "session_status",
        openapi.IN_QUERY,
        type=openapi.TYPE_STRING,
        description=_("scheduled | active | finished | canceled. Default: scheduled yashiriladi."),
    ),
    openapi.Parameter("time_type", openapi.IN_QUERY, type=openapi.TYPE_STRING),
    openapi.Parameter(
        "emergency_check",
        openapi.IN_QUERY,
        type=openapi.TYPE_BOOLEAN,
        description=_(
            "true / false — faqat shu `AttendenceTimeSlot.emergency_check` bo‘yicha yozuvlar."
        ),
    ),
    openapi.Parameter(
        "requirement_check",
        openapi.IN_QUERY,
        type=openapi.TYPE_BOOLEAN,
        description=_(
            "true / false — faqat shu `AttendenceTimeSlot.requirement_check` "
            "(majburiy sanoq) bo‘yicha."
        ),
    ),
    *CREATED_AT_RANGE_OPENAPI_PARAMETERS,
]

PRISONER_LEVEL_PARAMETERS = (
    *OBJECT_LEVEL_PARAMETERS,
    openapi.Parameter("result_status", openapi.IN_QUERY, type=openapi.TYPE_STRING),
)


class AttendanceDashboardPagination(LimitOffsetPagination):
    default_limit = 20

    def get_paginated_payload(self, items, *, extra=None):
        payload = {
            "count": self.count,
            "next": self.get_next_link(),
            "previous": self.get_previous_link(),
            "limit": self.limit,
            "offset": self.offset,
            "items": items,
        }
        if extra:
            payload.update(extra)
        return payload


class AttendanceDashboardPaginationMixin:
    pagination_class = AttendanceDashboardPagination
    _paginator = None

    @property
    def paginator(self):
        if self._paginator is None and self.pagination_class is not None:
            self._paginator = self.pagination_class()
        return self._paginator

    def paginate_items(self, items):
        if self.paginator is None:
            return None
        return self.paginator.paginate_queryset(items, self.request, view=self)

    def get_paginated_response(self, items, *, extra=None):
        return Response(self.paginator.get_paginated_payload(items, extra=extra), status=200)


class AttendanceObjectLevelDashboardBaseAPIView(AttendanceDashboardPaginationMixin, APIView):
    permission_classes: ClassVar = [IsAuthenticated]

    @swagger_auto_schema(
        operation_summary=_("Yo'qlama object-level dashboard"),
        operation_description=(
            _("Har bir yo‘qlama vaqti + obyekt bo‘yicha jami mahkumlar, ")
            + _("qatnashgan, kutilayotgan va kelmaganlar ")
            + _("soni hamda foizdagi progress.")
        ),
        manual_parameters=OBJECT_LEVEL_PARAMETERS,
        responses={
            200: openapi.Response(
                description=_("Hisobot ro‘yxati"),
                schema=_OBJECT_LEVEL_RESPONSE_SCHEMA,
                examples={"application/json": _OBJECT_LEVEL_EXAMPLE},
            ),
        },
        tags=[_("Yo'qlama dashboardi")],
    )
    def get(self, request, *args, **kwargs):
        data = get_object_level_dashboard(request.user, request.query_params)
        page = self.paginate_items(data["items"])
        if page is not None:
            return self.get_paginated_response(page, extra={"summary": data["summary"]})
        return Response(data, status=200)


class AttendancePrisonerLevelDashboardBaseAPIView(AttendanceDashboardPaginationMixin, APIView):
    permission_classes: ClassVar = [IsAuthenticated]

    @swagger_auto_schema(
        operation_summary=_("Yo'qlama prisoner-level dashboard"),
        operation_description=(
            _("Har bir faol tayinlangan mahkum uchun yo‘qlama natijasi ")
            + _("(present / missed / pending) va ")
            + _("`result_status` query parametri bilan filtrlash mumkin.")
        ),
        manual_parameters=PRISONER_LEVEL_PARAMETERS,
        responses={
            200: openapi.Response(
                description=_("Mahkumlar bo‘yicha qatorlar"),
                schema=_PRISONER_LEVEL_RESPONSE_SCHEMA,
                examples={"application/json": _PRISONER_LEVEL_EXAMPLE},
            ),
        },
        tags=[_("Yo'qlama dashboardi")],
    )
    def get(self, request, *args, **kwargs):
        data = get_prisoner_level_dashboard(request.user, request.query_params)
        page = self.paginate_items(data["items"])
        if page is not None:
            return self.get_paginated_response(page)
        return Response(data, status=200)
