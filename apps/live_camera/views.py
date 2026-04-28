from typing import ClassVar

from django.shortcuts import get_object_or_404
from drf_yasg import openapi
from drf_yasg.utils import swagger_auto_schema
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.cameras.models import CameraDevice
from apps.employes.permissions import (
    IsGuinOrSuperAdmin,
    IsManzilKoloniyaDashboardUser,
    IsMintaqaDashboardUser,
    IsObjectDashboardUser,
)

from .services import (
    LiveCameraServiceError,
    ensure_camera_access,
    get_visible_camera_queryset_for_user,
    resolve_camera_stream_url,
    serialize_camera,
    stop_camera_stream,
)

CLIENT_ID_QUERY_PARAMETER = openapi.Parameter(
    "client_id",
    openapi.IN_QUERY,
    description="Frontend yoki mobil sessiya ID si. Stream ochish uchun majburiy.",
    type=openapi.TYPE_STRING,
    required=True,
)

STOP_STREAM_REQUEST_SCHEMA = openapi.Schema(
    type=openapi.TYPE_OBJECT,
    required=["client_id"],
    properties={
        "client_id": openapi.Schema(
            type=openapi.TYPE_STRING,
            description="To'xtatiladigan stream sessiya ID si.",
        ),
    },
)

STREAM_URL_RESPONSE_SCHEMA = openapi.Schema(
    type=openapi.TYPE_OBJECT,
    properties={
        "camera": openapi.Schema(type=openapi.TYPE_OBJECT),
        "client_id": openapi.Schema(type=openapi.TYPE_STRING),
        "live_url": openapi.Schema(type=openapi.TYPE_STRING),
    },
)

STOP_STREAM_RESPONSE_SCHEMA = openapi.Schema(
    type=openapi.TYPE_OBJECT,
    properties={
        "client_id": openapi.Schema(type=openapi.TYPE_STRING),
        "service_response": openapi.Schema(type=openapi.TYPE_OBJECT),
    },
)


class BaseScopedCameraListAPIView(APIView):
    permission_classes: ClassVar = [IsAuthenticated]

    def get_queryset(self):
        return CameraDevice.objects.none()

    def get(self, request, *args, **kwargs):
        devices = self.get_queryset()
        return Response(
            {
                "count": devices.count(),
                "items": [serialize_camera(device, request=request) for device in devices],
            }
        )


class ObjectCameraListAPIView(BaseScopedCameraListAPIView):
    permission_classes: ClassVar = [IsAuthenticated, IsObjectDashboardUser]

    def get_queryset(self):
        return get_visible_camera_queryset_for_user(self.request.user)


class ManzilKoloniyaCameraListAPIView(BaseScopedCameraListAPIView):
    permission_classes: ClassVar = [IsAuthenticated, IsManzilKoloniyaDashboardUser]

    def get_queryset(self):
        return get_visible_camera_queryset_for_user(self.request.user)


class MintaqaCameraListAPIView(BaseScopedCameraListAPIView):
    permission_classes: ClassVar = [IsAuthenticated, IsMintaqaDashboardUser]

    def get_queryset(self):
        return get_visible_camera_queryset_for_user(self.request.user)


class GuinCameraListAPIView(BaseScopedCameraListAPIView):
    permission_classes: ClassVar = [IsAuthenticated, IsGuinOrSuperAdmin]

    def get_queryset(self):
        return get_visible_camera_queryset_for_user(self.request.user)


class CameraLiveURLAPIView(APIView):
    permission_classes: ClassVar = [IsAuthenticated]

    @swagger_auto_schema(
        operation_summary="Kamera live stream URL olish",
        operation_description=(
            "Tanlangan kamera uchun tashqi live servisdan stream URL olib qaytaradi. "
            "`client_id` query param majburiy."
        ),
        manual_parameters=[CLIENT_ID_QUERY_PARAMETER],
        responses={200: STREAM_URL_RESPONSE_SCHEMA},
        tags=["Live Camera"],
    )
    def get(self, request, *args, **kwargs):
        client_id = str(request.query_params.get("client_id", "")).strip()
        if not client_id:
            raise ValidationError({"client_id": "client_id query param berilishi shart."})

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
        ensure_camera_access(user=request.user, camera=camera)

        try:
            live_url = resolve_camera_stream_url(device=camera, client_id=client_id)
        except LiveCameraServiceError as exc:
            return Response({"detail": str(exc)}, status=502)

        return Response(
            {
                "camera": serialize_camera(camera, request=request),
                "client_id": client_id,
                "live_url": live_url,
            }
        )


class StopCameraStreamAPIView(APIView):
    permission_classes: ClassVar = [IsAuthenticated]

    @swagger_auto_schema(
        operation_summary="Kamera stream sessiyasini to'xtatish",
        operation_description=(
            "Frontend stop bosganda yuboriladigan endpoint. "
            "`client_id` ni olib `LIVE_STOP_CAMERA_SERVICE_URL` ga uzatadi."
        ),
        request_body=STOP_STREAM_REQUEST_SCHEMA,
        responses={200: STOP_STREAM_RESPONSE_SCHEMA},
        tags=["Live Camera"],
    )
    def post(self, request, *args, **kwargs):
        client_id = str(request.data.get("client_id", "")).strip()
        if not client_id:
            raise ValidationError({"client_id": "client_id body ichida berilishi shart."})

        try:
            service_response = stop_camera_stream(client_id=client_id)
        except LiveCameraServiceError as exc:
            return Response({"detail": str(exc)}, status=502)

        return Response(
            {
                "client_id": client_id,
                "service_response": service_response,
            }
        )
