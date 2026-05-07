from __future__ import annotations

import binascii
import logging
from typing import ClassVar

from rest_framework import status
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import CameraDevice
from .services import (
    CameraEventParseError,
    CameraEventSkipError,
    create_real_human_detection_event,
    get_unread_detection_events,
    mark_detection_events_as_notified,
)

logger = logging.getLogger(__name__)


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

    IMAGE_FILE_KEYS: ClassVar[tuple[str, ...]] = (
        "intrusionImage",
        "image",
        "alarmPicture",
        "detectionPicture",
        "picture",
        "photo",
        "snapshot",
    )
    XML_KEYS: ClassVar[tuple[str, ...]] = ("fielddetection", "event_log", "Event_log", "xml")

    @classmethod
    def _truncate_text(cls, value, limit=220):
        text = str(value).replace("\r", " ").replace("\n", " ").strip()
        if len(text) <= limit:
            return text
        return f"{text[:limit]}..."

    @classmethod
    def _peek_uploaded_file_bytes(cls, uploaded_file, length=48):
        if uploaded_file is None:
            return b""
        chunk = uploaded_file.read(length)
        if hasattr(uploaded_file, "seek"):
            uploaded_file.seek(0)
        return chunk or b""

    @classmethod
    def _uploaded_file_debug_info(cls, key, uploaded_file):
        sample = cls._peek_uploaded_file_bytes(uploaded_file)
        content_type = getattr(uploaded_file, "content_type", None)
        filename = getattr(uploaded_file, "name", None)
        size = getattr(uploaded_file, "size", None)
        hex_preview = binascii.hexlify(sample).decode("ascii") if sample else ""
        text_preview = ""
        if "xml" in (content_type or "").lower() or str(filename or "").lower().endswith(".xml"):
            text_preview = cls._truncate_text(sample.decode("utf-8", errors="ignore"))
        return {
            "key": key,
            "name": filename,
            "content_type": content_type,
            "size": size,
            "hex_preview": hex_preview,
            "text_preview": text_preview,
        }

    @classmethod
    def _log_request_diagnostics(cls, request, *, is_form_request, raw_body=b""):
        client_ip = request.META.get("REMOTE_ADDR")
        content_length = request.META.get("CONTENT_LENGTH")
        logger.warning(
            (
                "camera event webhook request: client_ip=%s "
                "content_type=%s content_length=%s is_form=%s"
            ),
            client_ip,
            request.content_type,
            content_length,
            is_form_request,
        )

        if is_form_request:
            for key, value in request.data.items():
                if hasattr(value, "read"):
                    continue
                logger.warning(
                    "camera event webhook data field: key=%s type=%s preview=%s",
                    key,
                    type(value).__name__,
                    cls._truncate_text(value),
                )
            for key in request.FILES:
                logger.warning(
                    "camera event webhook file field: %s",
                    cls._uploaded_file_debug_info(key, request.FILES.get(key)),
                )
        elif raw_body:
            logger.warning(
                "camera event webhook raw body: size=%s hex_preview=%s text_preview=%s",
                len(raw_body),
                binascii.hexlify(raw_body[:48]).decode("ascii"),
                cls._truncate_text(raw_body[:300].decode("utf-8", errors="ignore")),
            )

    @classmethod
    def _looks_like_xml_text(cls, value):
        if not isinstance(value, str):
            return False
        stripped = value.lstrip()
        return stripped.startswith("<?xml") or stripped.startswith("<EventNotificationAlert")

    @classmethod
    def _looks_like_xml_file(cls, key, uploaded_file):
        content_type = (getattr(uploaded_file, "content_type", "") or "").lower()
        file_name = (getattr(uploaded_file, "name", "") or key or "").lower()
        key_lower = (key or "").lower()

        if key_lower in {item.lower() for item in cls.XML_KEYS}:
            return True
        if "xml" in content_type:
            return True
        return file_name.endswith(".xml")

    @classmethod
    def _extract_xml_source(cls, request):
        for key in cls.XML_KEYS:
            value = request.data.get(key)
            if value:
                logger.warning(
                    "camera event webhook: xml payload selected from known data key=%s",
                    key,
                )
                return value

        for key, value in request.data.items():
            if cls._looks_like_xml_text(value):
                logger.warning("camera event webhook: xml payload read from data key=%s", key)
                return value

        for key in cls.XML_KEYS:
            xml_file = request.FILES.get(key)
            if xml_file is None:
                continue
            raw = xml_file.read()
            if hasattr(xml_file, "seek"):
                xml_file.seek(0)
            if raw:
                logger.warning(
                    "camera event webhook: xml payload read from file key=%s info=%s",
                    key,
                    cls._uploaded_file_debug_info(key, xml_file),
                )
                return raw.decode("utf-8", errors="ignore")

        for key in request.FILES:
            xml_file = request.FILES.get(key)
            if xml_file is None or not cls._looks_like_xml_file(key, xml_file):
                continue
            raw = xml_file.read()
            if hasattr(xml_file, "seek"):
                xml_file.seek(0)
            if raw:
                logger.warning(
                    ("camera event webhook: xml payload read from fallback file key=%s info=%s"),
                    key,
                    cls._uploaded_file_debug_info(key, xml_file),
                )
                return raw.decode("utf-8", errors="ignore")
        return None

    @classmethod
    def _looks_like_image_file(cls, key, uploaded_file):
        content_type = (getattr(uploaded_file, "content_type", "") or "").lower()
        file_name = (getattr(uploaded_file, "name", "") or "").lower()
        key_lower = (key or "").lower()
        image_keys = {item.lower() for item in cls.IMAGE_FILE_KEYS}
        xml_keys = {item.lower() for item in cls.XML_KEYS}

        if key_lower in image_keys:
            return True
        if key_lower in xml_keys:
            return False
        if content_type.startswith("image/"):
            return True
        return file_name.endswith((".jpg", ".jpeg", ".png", ".webp", ".bmp", ".gif"))

    @classmethod
    def _extract_image_file(cls, request):
        for key in cls.IMAGE_FILE_KEYS:
            explicit_file = request.FILES.get(key)
            if explicit_file is not None:
                logger.warning(
                    "camera event webhook: explicit image file selected key=%s info=%s",
                    key,
                    cls._uploaded_file_debug_info(key, explicit_file),
                )
                return explicit_file

        if request.FILES:
            for key in request.FILES:
                fallback_file = request.FILES.get(key)
                if fallback_file is None or not cls._looks_like_image_file(key, fallback_file):
                    continue
                logger.warning(
                    ("camera event webhook: fallback image file key=%s available_keys=%s info=%s"),
                    key,
                    list(request.FILES.keys()),
                    cls._uploaded_file_debug_info(key, fallback_file),
                )
                return fallback_file
        return None

    def post(self, request, *args, **kwargs):
        ct = (request.content_type or "").lower()
        raw_body = b""
        is_form_request = "multipart" in ct or "form" in ct

        if is_form_request:
            xml_source = self._extract_xml_source(request)
            image_file = self._extract_image_file(request)
        else:
            xml_source = None
            raw_body = request._request.body or b""
            image_file = None
            # Ba'zi kameralar / proksilar to‘g‘ridan-to‘g‘ri XML body yuboradi (multipart emas)
            if raw_body:
                raw = raw_body.strip()
                if raw.startswith(b"<"):
                    xml_source = raw.decode("utf-8", errors="ignore")

        self._log_request_diagnostics(request, is_form_request=is_form_request, raw_body=raw_body)

        try:
            event = create_real_human_detection_event(xml_source=xml_source, image_file=image_file)
        except CameraEventSkipError as exc:
            data_keys = list(request.data.keys()) if is_form_request else []
            file_keys = list(request.FILES.keys()) if is_form_request else []
            logger.warning(
                "camera event webhook skipped: %s content_type=%s data_keys=%s file_keys=%s",
                exc,
                request.content_type,
                data_keys,
                file_keys,
            )
            return Response(
                {"detail": str(exc), "created": False, "skipped": True},
                status=status.HTTP_200_OK,
            )
        except CameraEventParseError as exc:
            data_keys = list(request.data.keys()) if is_form_request else []
            file_keys = list(request.FILES.keys()) if is_form_request else []
            logger.warning(
                "camera event webhook: %s content_type=%s data_keys=%s file_keys=%s",
                exc,
                request.content_type,
                data_keys,
                file_keys,
            )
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
