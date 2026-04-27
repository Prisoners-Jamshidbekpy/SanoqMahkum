from __future__ import annotations

from typing import ClassVar

from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import CameraDevice
from .services import get_unread_detection_events, mark_detection_events_as_notified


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
        events = list(get_unread_detection_events())
        should_mark_read = request.query_params.get("mark_read", "1") != "0"
        if should_mark_read:
            mark_detection_events_as_notified(events)

        return Response(
            {
                "count": len(events),
                "items": [
                    {
                        "id": event.id,
                        "name": event.name,
                        "description": event.description,
                        "event_type": event.event_type,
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
