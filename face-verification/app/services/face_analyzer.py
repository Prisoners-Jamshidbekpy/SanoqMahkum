import asyncio
import threading
from dataclasses import dataclass
from typing import Any

from app.core.config import settings
from app.core.model_dependencies import FaceAnalysis, ensure_model_dependencies, np
from app.exceptions import FaceExtractionError


@dataclass(frozen=True)
class ExtractedFace:
    embedding: Any
    face_count: int
    bbox: list[int]


class FaceAnalyzerService:
    def __init__(self) -> None:
        self._app: Any | None = None
        self._lock = threading.RLock()

    async def load(self) -> Any:
        return await asyncio.to_thread(self._load_sync)

    async def extract_main_face(self, image: Any) -> ExtractedFace:
        return await asyncio.to_thread(self._extract_main_face_sync, image)

    def _load_sync(self) -> Any:
        ensure_model_dependencies()

        if self._app is not None:
            return self._app

        with self._lock:
            if self._app is not None:
                return self._app

            analyzer = FaceAnalysis(name=settings.insightface_model)
            try:
                analyzer.prepare(
                    ctx_id=0,
                    det_size=(settings.detection_size, settings.detection_size),
                )
                print("InsightFace model loaded with GPU provider if available.")
            except Exception as exc:
                print(f"GPU prepare failed, falling back to CPU: {exc}")
                analyzer.prepare(
                    ctx_id=-1,
                    det_size=(settings.detection_size, settings.detection_size),
                )
                print("InsightFace model loaded with CPU provider.")

            self._app = analyzer
            return self._app

    def _extract_main_face_sync(self, image: Any) -> ExtractedFace:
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
