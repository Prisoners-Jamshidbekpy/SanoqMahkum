"""Detection event rasmlarini JPEG (`.jpg`) sifatida saqlash."""

from __future__ import annotations

import os
from io import BytesIO

from django.core.files.base import ContentFile
from django.utils import timezone
from PIL import Image, UnidentifiedImageError

from apps.base.utils import generate_uuid


def human_detection_event_image_upload_to(_instance, filename: str) -> str:
    """Har doim `detection_events/<vaqt+uuid>.jpg` — kamera yoki brauzer nomi e’tibordan chetda."""
    _ = filename
    unique = f"{timezone.now().strftime('%Y%m%d%H%M%S')}{generate_uuid().replace('-', '')[:16]}"
    return f"detection_events/{unique}.jpg"


def raw_bytes_to_jpeg_content(
    raw: bytes,
    *,
    original_name: str = "frame.jpg",
) -> ContentFile:
    if not raw:
        raise ValueError("empty image bytes")
    bio = BytesIO(raw)
    try:
        image = Image.open(bio)
    except UnidentifiedImageError as exc:
        raise ValueError("unrecognized image data") from exc
    image.load()
    image = image.convert("RGB")
    out = BytesIO()
    image.save(out, format="JPEG", quality=88, optimize=True)
    out.seek(0)
    stem = os.path.splitext(os.path.basename(original_name))[0] or "frame"
    return ContentFile(out.read(), name=f"{stem}.jpg")


def uploaded_file_to_jpeg_content(django_file) -> ContentFile:
    raw = django_file.read()
    if hasattr(django_file, "seek"):
        django_file.seek(0)
    hint = getattr(django_file, "name", None) or "upload.jpg"
    return raw_bytes_to_jpeg_content(raw, original_name=hint)
