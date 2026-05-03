"""Inspektor mobil sessiyasi (`build_scoped_user`) bo‘yicha kamera eventlari va live kameralar."""

from __future__ import annotations

from typing import ClassVar

from django.shortcuts import get_object_or_404
from drf_yasg.utils import swagger_auto_schema
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.cameras.api.v1.event_list_base import (
    MANZIL_KOLONIYA_EVENT_LIST_PARAMETERS,
    BaseHumanDetectionEventListAPIView,
)
from apps.cameras.models import CameraDevice
from apps.cameras.services import (
    get_human_detection_event_list_queryset,
    scope_human_detection_events_for_user,
)
from apps.common.api.created_at_params import (
    CREATED_AT_RANGE_OPENAPI_PARAMETERS,
    apply_created_at_params,
)
from apps.live_camera.services import (
    LiveCameraServiceError,
    ensure_camera_access,
    get_visible_camera_queryset_for_user,
    resolve_camera_stream_url,
    serialize_camera,
)
from apps.live_camera.views import STREAM_URL_RESPONSE_SCHEMA

from .services import build_scoped_user, get_active_scope
from .views import InspectorSessionRequiredMixin


class InspectorHumanDetectionEventListAPIView(
    InspectorSessionRequiredMixin,
    BaseHumanDetectionEventListAPIView,
):
    """Sessiyadagi rol: Manzil koloniya (koloniya) yoki Inspektor (tanlangan obyekt)."""

    permission_classes: ClassVar = [IsAuthenticated]

    @swagger_auto_schema(
        operation_summary="Inspektor app: detection eventlar ro‘yxati",
        operation_description=(
            "Mobil inspektor sessiyasi bo‘yicha chegaralangan. "
            "Manzil koloniya rejimida koloniya bo‘yicha, inspektor rejimida faqat tanlangan obyekt."
        ),
        manual_parameters=MANZIL_KOLONIYA_EVENT_LIST_PARAMETERS,
        tags=["Inspektor Cameras"],
    )
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)

    def get_queryset(self):
        scope = get_active_scope(self.request.user)
        scoped_user = build_scoped_user(self.request.user, scope)
        return scope_human_detection_events_for_user(
            get_human_detection_event_list_queryset(),
            scoped_user,
        )


class InspectorCameraListAPIView(InspectorSessionRequiredMixin, APIView):
    permission_classes: ClassVar = [IsAuthenticated]

    @swagger_auto_schema(
        operation_summary="Inspektor app: ko‘rinadigan kameralar",
        operation_description=(
            "Sessiya tanlovi bo‘yicha `stream_url_endpoint` inspektor stream URLiga ishora qiladi."
        ),
        manual_parameters=CREATED_AT_RANGE_OPENAPI_PARAMETERS,
        tags=["Inspektor Cameras"],
    )
    def get(self, request, *args, **kwargs):
        scope = get_active_scope(request.user)
        scoped_user = build_scoped_user(request.user, scope)
        devices = apply_created_at_params(
            get_visible_camera_queryset_for_user(scoped_user),
            request,
        )
        return Response(
            {
                "count": devices.count(),
                "items": [
                    serialize_camera(
                        device,
                        request=request,
                        stream_url_reverse_name="inspektor-camera-stream-url",
                    )
                    for device in devices
                ],
            }
        )


class InspectorCameraStreamURLAPIView(InspectorSessionRequiredMixin, APIView):
    permission_classes: ClassVar = [IsAuthenticated]

    @swagger_auto_schema(
        operation_summary="Inspektor app: kamera live stream URL",
        operation_description=(
            "Tashqi live servis URLi. Ruxsat inspektor sessiyasi bo‘yicha tekshiriladi "
            "(ro‘yxat bilan bir xil)."
        ),
        responses={200: STREAM_URL_RESPONSE_SCHEMA},
        tags=["Inspektor Cameras"],
    )
    def get(self, request, *args, **kwargs):
        client_id = str(request.user.id)
        scope = get_active_scope(request.user)
        scoped_user = build_scoped_user(request.user, scope)

        camera = get_object_or_404(
            CameraDevice.objects.select_related(
                "object",
                "object__colony",
                "object__colony__province",
                "object__colony__province__region",
            ),
            pk=kwargs["pk"],
            is_active=True,
        )
        ensure_camera_access(user=scoped_user, camera=camera)

        try:
            live_url = resolve_camera_stream_url(device=camera, client_id=client_id)
        except LiveCameraServiceError as exc:
            return Response({"detail": str(exc)}, status=502)

        return Response(
            {
                "camera": serialize_camera(
                    camera,
                    request=request,
                    stream_url_reverse_name="inspektor-camera-stream-url",
                ),
                "client_id": client_id,
                "live_url": live_url,
            }
        )
