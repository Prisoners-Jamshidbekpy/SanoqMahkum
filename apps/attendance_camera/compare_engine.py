from __future__ import annotations

import base64
import os
import threading
from dataclasses import dataclass
from typing import Any

import requests


class CompareEngineError(Exception):
    """Base error for embedded face comparison flow."""


class ImageDownloadError(CompareEngineError):
    """Raised when an image cannot be downloaded or decoded."""


class FaceExtractionError(CompareEngineError):
    """Raised when a face cannot be extracted from an image."""


class ServiceDependencyError(CompareEngineError):
    """Raised when model/runtime dependencies are missing."""


try:
    import cv2
    import numpy as np
    from insightface.app import FaceAnalysis
except ImportError as exc:
    cv2 = None
    np = None
    FaceAnalysis = None
    MODEL_IMPORT_ERROR: ImportError | None = exc
else:
    MODEL_IMPORT_ERROR = None


def ensure_model_dependencies() -> None:
    if MODEL_IMPORT_ERROR is None:
        return

    missing_package = getattr(MODEL_IMPORT_ERROR, "name", str(MODEL_IMPORT_ERROR))
    raise ServiceDependencyError(f"missing_dependency:{missing_package}")


def _env_int(
    name: str,
    default: int,
    *,
    minimum: int | None = None,
    maximum: int | None = None,
) -> int:
    try:
        value = int(os.getenv(name, str(default)))
    except ValueError:
        return default

    if minimum is not None and value < minimum:
        return default
    if maximum is not None and value > maximum:
        return default
    return value


def _env_float(
    name: str,
    default: float,
    *,
    minimum: float | None = None,
    maximum: float | None = None,
) -> float:
    try:
        value = float(os.getenv(name, str(default)))
    except ValueError:
        return default

    if minimum is not None and value < minimum:
        return default
    if maximum is not None and value > maximum:
        return default
    return value


INSIGHTFACE_MODEL = os.getenv("INSIGHTFACE_MODEL", "buffalo_l")
DETECTION_SIZE = _env_int("DETECTION_SIZE", 640, minimum=320)
FACE_MATCH_THRESHOLD = _env_float("FACE_MATCH_THRESHOLD", 0.50, minimum=0, maximum=1)
FACE_MATCH_MIN_MATCHES = _env_int("FACE_MATCH_MIN_MATCHES", 2, minimum=2, maximum=3)
IMAGE_DOWNLOAD_TIMEOUT = _env_int("IMAGE_DOWNLOAD_TIMEOUT", 15, minimum=1)
MAX_IMAGE_BYTES = _env_int("MAX_IMAGE_BYTES", 10 * 1024 * 1024, minimum=1024)


@dataclass(frozen=True)
class ExtractedFace:
    embedding: Any
    face_count: int
    bbox: list[int]


class FaceAnalyzerService:
    def __init__(self) -> None:
        self._app: Any | None = None
        self._lock = threading.RLock()

    def _load_sync(self) -> Any:
        ensure_model_dependencies()

        if self._app is not None:
            return self._app

        with self._lock:
            if self._app is not None:
                return self._app

            analyzer = FaceAnalysis(name=INSIGHTFACE_MODEL)
            try:
                analyzer.prepare(
                    ctx_id=0,
                    det_size=(DETECTION_SIZE, DETECTION_SIZE),
                )
            except Exception:
                analyzer.prepare(
                    ctx_id=-1,
                    det_size=(DETECTION_SIZE, DETECTION_SIZE),
                )

            self._app = analyzer
            return self._app

    def extract_main_face(self, image: Any) -> ExtractedFace:
        with self._lock:
            faces = self._load_sync().get(image)

        if not faces:
            raise FaceExtractionError("face_not_found")

        main_face = max(faces, key=self._face_area)
        embedding = main_face.embedding / np.linalg.norm(main_face.embedding)
        bbox = [int(value) for value in main_face.bbox]
        return ExtractedFace(embedding=embedding, face_count=len(faces), bbox=bbox)

    @staticmethod
    def _face_area(face: Any) -> float:
        x1, y1, x2, y2 = face.bbox
        return float(max(0, x2 - x1) * max(0, y2 - y1))


face_analyzer = FaceAnalyzerService()


def _validate_content_length(content_length: str | None) -> None:
    if not content_length:
        return

    try:
        size = int(content_length)
    except ValueError:
        return

    if size > MAX_IMAGE_BYTES:
        raise ImageDownloadError("image_too_large")


def _bytes_to_cv_image(data: bytes) -> Any:
    if len(data) > MAX_IMAGE_BYTES:
        raise ImageDownloadError("image_too_large")
    image_array = np.frombuffer(data, dtype=np.uint8)
    image = cv2.imdecode(image_array, cv2.IMREAD_COLOR)
    if image is None:
        raise ImageDownloadError("invalid_image")
    return image


def _download_image_http(url: str) -> Any:
    ensure_model_dependencies()

    try:
        response = requests.get(
            url,
            timeout=IMAGE_DOWNLOAD_TIMEOUT,
            stream=True,
            headers={"User-Agent": "attendance-camera-face-compare/1.0"},
        )
        response.raise_for_status()
    except requests.RequestException as exc:
        raise ImageDownloadError(f"url_error_{exc}") from exc

    _validate_content_length(response.headers.get("Content-Length"))

    data = bytearray()
    for chunk in response.iter_content(chunk_size=8192):
        if not chunk:
            continue
        data.extend(chunk)
        if len(data) > MAX_IMAGE_BYTES:
            raise ImageDownloadError("image_too_large")

    if len(data) > MAX_IMAGE_BYTES:
        raise ImageDownloadError("image_too_large")

    return _bytes_to_cv_image(bytes(data))


def load_image(source: str) -> Any:
    """HTTP(S) manzil yoki `data:image/...;base64,...` dan OpenCV tasvir."""
    ensure_model_dependencies()
    raw = (source or "").strip()
    if not raw:
        raise ImageDownloadError("empty_source")

    lower = raw.lower()
    if lower.startswith("data:"):
        try:
            _meta, b64_part = raw.split(",", 1)
        except ValueError as exc:
            raise ImageDownloadError("invalid_data_url") from exc
        if "base64" not in _meta.lower():
            raise ImageDownloadError("data_url_must_be_base64")
        try:
            binary = base64.b64decode(b64_part.strip(), validate=False)
        except (ValueError, TypeError) as exc:
            raise ImageDownloadError("invalid_base64") from exc
        return _bytes_to_cv_image(binary)

    if lower.startswith("http://") or lower.startswith("https://"):
        return _download_image_http(raw)

    raise ImageDownloadError("unsupported_image_source")


def download_image(url: str) -> Any:
    """Eski nom: faqat HTTP(S) URL (testlar / tashqi chaqiriqlar uchun)."""
    return _download_image_http((url or "").strip())


def _extract_face_from_source(source: str) -> ExtractedFace:
    image = load_image(source)
    return face_analyzer.extract_main_face(image)


def _cosine_similarity(a: Any, b: Any) -> float:
    a_norm = a / np.linalg.norm(a)
    b_norm = b / np.linalg.norm(b)
    return float(np.dot(a_norm, b_norm))


def _normalize_threshold(value: Any) -> float:
    if value is None:
        return FACE_MATCH_THRESHOLD

    try:
        threshold = float(value)
    except (TypeError, ValueError):
        return FACE_MATCH_THRESHOLD

    if 0 <= threshold <= 1:
        return threshold
    return FACE_MATCH_THRESHOLD


def _normalize_min_matches(value: Any) -> int:
    if value is None:
        return FACE_MATCH_MIN_MATCHES

    try:
        min_matches = int(value)
    except (TypeError, ValueError):
        return FACE_MATCH_MIN_MATCHES

    if 2 <= min_matches <= 3:
        return min_matches
    return FACE_MATCH_MIN_MATCHES


def compare_faces_payload(payload: dict) -> dict:
    user_id = payload.get("user_id")
    back_image = str(payload.get("back_image") or "")
    if not user_id or not back_image:
        raise ValueError("user_id and back_image are required.")

    front_images = [
        str(payload.get("front_image1") or ""),
        str(payload.get("front_image2") or ""),
        str(payload.get("front_image3") or ""),
    ]
    threshold = _normalize_threshold(payload.get("threshold"))
    required_matches = _normalize_min_matches(payload.get("min_matches"))

    back_face = _extract_face_from_source(back_image)
    matches_count = 0

    for front_image in front_images:
        if not front_image:
            continue
        try:
            front_face = _extract_face_from_source(front_image)
        except (ImageDownloadError, FaceExtractionError):
            continue

        similarity = _cosine_similarity(back_face.embedding, front_face.embedding)
        if similarity >= threshold:
            matches_count += 1

    return {
        "user_id": str(user_id),
        "matched": matches_count >= required_matches,
    }
