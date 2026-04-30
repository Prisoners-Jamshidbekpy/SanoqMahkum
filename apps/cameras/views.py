from __future__ import annotations

from typing import ClassVar

from rest_framework import status
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import CameraDevice
from .services import (
    CameraEventParseError,
    create_real_human_detection_event,
    get_unread_detection_events,
    mark_detection_events_as_notified,
)


class CameraDeviceListAPIView(APIView):
    permission_classes: ClassVar = [AllowAny]

    def get(self, request, *args, **kwargs):
        devices = CameraDevice.objects.filter(is_active=True).order_by("ipv4_address", "id")
        return Response(
            {
                "count": devices.count(),
                "items": [
                    {
                        "id": device.id,
                        "name": device.name,
                        "ipv4_address": device.ipv4_address,
                        "port": device.port,
                        "object_id": device.object_id,
                    }
                    for device in devices
                ],
            }
        )


class HumanDetectionNotificationAPIView(APIView):
    permission_classes: ClassVar = [AllowAny]

    def get(self, request, *args, **kwargs):
        include_read = request.query_params.get("include_read", "1") == "1"
        events = list(get_unread_detection_events(is_simulated=True, unread_only=not include_read))
        should_mark_read = request.query_params.get("mark_read", "1") != "0"
        if should_mark_read:
            mark_detection_events_as_notified([e for e in events if not e.is_read])

        return Response(
            {
                "count": len(events),
                "items": [
                    {
                        "id": event.id,
                        "name": event.name,
                        "description": event.description,
                        "event_type": event.event_type,
                        "is_read": event.is_read,
                        "timestamp": event.timestamp.isoformat() if event.timestamp else None,
                        "camera": {
                            "id": event.camera_device_id,
                            "name": event.camera_device.name if event.camera_device_id else None,
                            "ipv4_address": (
                                event.camera_device.ipv4_address if event.camera_device_id else None
                            ),
                        },
                        "image_url": request.build_absolute_uri(event.image.url)
                        if event.image
                        else None,
                    }
                    for event in events
                ],
            }
        )


class RealHumanDetectionNotificationAPIView(APIView):
    permission_classes: ClassVar = [AllowAny]

    def get(self, request, *args, **kwargs):
        include_read = request.query_params.get("include_read", "1") == "1"
        events = list(get_unread_detection_events(is_simulated=False, unread_only=not include_read))
        should_mark_read = request.query_params.get("mark_read", "1") != "0"
        if should_mark_read:
            mark_detection_events_as_notified([e for e in events if not e.is_read])

        return Response(
            {
                "count": len(events),
                "items": [
                    {
                        "id": event.id,
                        "name": event.name,
                        "description": event.description,
                        "event_type": event.event_type,
                        "is_read": event.is_read,
                        "timestamp": event.timestamp.isoformat() if event.timestamp else None,
                        "camera": {
                            "id": event.camera_device_id,
                            "name": event.camera_device.name if event.camera_device_id else None,
                            "ipv4_address": (
                                event.camera_device.ipv4_address if event.camera_device_id else None
                            ),
                        },
                        "image_url": request.build_absolute_uri(event.image.url)
                        if event.image
                        else None,
                    }
                    for event in events
                ],
            }
        )


class CameraEventWebhookAPIView(APIView):
    authentication_classes: ClassVar = []
    permission_classes: ClassVar = [AllowAny]
    parser_classes: ClassVar = [MultiPartParser, FormParser]

    def post(self, request, *args, **kwargs):
        xml_source = request.data.get("fielddetection") or request.data.get("event_log")
        image_file = request.FILES.get("intrusionImage") or request.FILES.get("image")

        try:
            event = create_real_human_detection_event(xml_source=xml_source, image_file=image_file)
        except CameraEventParseError as exc:
            return Response(
                {"detail": str(exc), "created": False},
                status=status.HTTP_400_BAD_REQUEST,
            )

        return Response(
            {
                "detail": "OK",
                "created": True,
                "event_id": event.id,
                "camera_id": event.camera_device_id,
            },
            status=status.HTTP_201_CREATED,
        )
