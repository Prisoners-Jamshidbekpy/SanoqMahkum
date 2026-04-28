from __future__ import annotations

import os

import requests
from django.urls import reverse
from rest_framework.exceptions import PermissionDenied

from apps.cameras.models import CameraDevice


class LiveCameraServiceError(Exception):
    pass


def _env_int(name: str, default: int) -> int:
    raw_value = os.getenv(name)
    if raw_value is None or raw_value == "":
        return default
    try:
        return int(raw_value)
    except ValueError:
        return default


LIVE_CAMERA_SERVICE_URL = os.getenv("LIVE_CAMERA_SERVICE_URL", "").strip()
LIVE_STOP_CAMERA_SERVICE_URL = os.getenv("LIVE_STOP_CAMERA_SERVICE_URL", "").strip()
LIVE_CAMERA_SERVICE_TOKEN = os.getenv("LIVE_CAMERA_SERVICE_TOKEN", "").strip()
LIVE_CAMERA_SERVICE_TIMEOUT = _env_int("LIVE_CAMERA_SERVICE_TIMEOUT", 15)


def get_visible_camera_queryset_for_user(user):
    queryset = CameraDevice.objects.filter(is_active=True).select_related(
        "object",
        "object__colony",
        "object__colony__province",
        "object__colony__province__region",
    )
    if not user or not user.is_authenticated:
        return queryset.none()

    role = getattr(user, "role", None)
    if role in {"GUIN", "SUPERADMIN"}:
        return queryset.order_by("ipv4_address", "id")
    if role in {"MINTAQA", "MINTAQA_ADMIN"} and getattr(user, "region_id", None):
        return queryset.filter(object__colony__province__region_id=user.region_id).order_by(
            "ipv4_address", "id"
        )
    if role in {"MANZIL_KOLONIYA", "KALONIYA_ADMIN"} and getattr(user, "colony_id", None):
        scoped_queryset = queryset.filter(object__colony_id=user.colony_id)
        if getattr(user, "object_id", None):
            scoped_queryset = scoped_queryset.filter(object_id=user.object_id)
        return scoped_queryset.order_by("ipv4_address", "id")
    if role == "INSPEKTOR" and getattr(user, "object_id", None):
        return queryset.filter(object_id=user.object_id).order_by("ipv4_address", "id")
    return queryset.none()


def ensure_camera_access(*, user, camera: CameraDevice):
    if not get_visible_camera_queryset_for_user(user).filter(pk=camera.pk).exists():
        raise PermissionDenied("Sizga bu kamerani ko'rishga ruxsat berilmagan.")


def serialize_camera(device: CameraDevice, *, request=None) -> dict:
    stream_url_endpoint = None
    if request is not None:
        stream_url_endpoint = request.build_absolute_uri(
            reverse("live-camera-stream-url", kwargs={"pk": device.pk})
        )
    return {
        "id": device.id,
        "name": device.name,
        "ipv4_address": device.ipv4_address,
        "port": device.port,
        "username": device.username,
        "object_id": device.object_id,
        "colony_id": device.object.colony_id if device.object_id else None,
        "region_id": device.object.colony.province.region_id if device.object_id else None,
        "stream_url_endpoint": stream_url_endpoint,
    }


def _extract_live_url(payload) -> str | None:
    if isinstance(payload, dict):
        for key in ("url", "live_url", "stream_url", "streamUrl", "play_url", "playUrl"):
            value = payload.get(key)
            if isinstance(value, str) and value.strip():
                return value.strip()
        for nested_key in ("data", "result", "payload"):
            nested_value = payload.get(nested_key)
            resolved = _extract_live_url(nested_value)
            if resolved:
                return resolved
    return None


def resolve_camera_stream_url(*, device: CameraDevice, client_id: str) -> str:
    if not LIVE_CAMERA_SERVICE_URL:
        raise LiveCameraServiceError("LIVE_CAMERA_SERVICE_URL sozlanmagan.")

    payload = {
        "camera_ip": device.ipv4_address,
        "client_id": client_id,
    }
    headers = {"Accept": "application/json"}
    if LIVE_CAMERA_SERVICE_TOKEN:
        headers["Authorization"] = f"Bearer {LIVE_CAMERA_SERVICE_TOKEN}"

    try:
        response = requests.post(
            LIVE_CAMERA_SERVICE_URL,
            json=payload,
            headers=headers,
            timeout=LIVE_CAMERA_SERVICE_TIMEOUT,
        )
        response.raise_for_status()
    except requests.RequestException as exc:
        raise LiveCameraServiceError(f"Live camera service xatosi: {exc}") from exc

    try:
        response_payload = response.json()
    except ValueError as exc:
        raise LiveCameraServiceError("Live camera service JSON qaytarmadi.") from exc

    live_url = _extract_live_url(response_payload)
    if not live_url:
        raise LiveCameraServiceError("Live camera service response ichida URL topilmadi.")
    return live_url


def stop_camera_stream(*, client_id: str) -> dict:
    if not LIVE_STOP_CAMERA_SERVICE_URL:
        raise LiveCameraServiceError("LIVE_STOP_CAMERA_SERVICE_URL sozlanmagan.")

    payload = {"client_id": client_id}
    headers = {"Accept": "application/json"}
    if LIVE_CAMERA_SERVICE_TOKEN:
        headers["Authorization"] = f"Bearer {LIVE_CAMERA_SERVICE_TOKEN}"

    try:
        response = requests.post(
            LIVE_STOP_CAMERA_SERVICE_URL,
            json=payload,
            headers=headers,
            timeout=LIVE_CAMERA_SERVICE_TIMEOUT,
        )
        response.raise_for_status()
    except requests.RequestException as exc:
        raise LiveCameraServiceError(f"Live stop camera service xatosi: {exc}") from exc

    try:
        response_payload = response.json()
    except ValueError as exc:
        raise LiveCameraServiceError("Live stop camera service JSON qaytarmadi.") from exc

    return response_payload if isinstance(response_payload, dict) else {"result": response_payload}
