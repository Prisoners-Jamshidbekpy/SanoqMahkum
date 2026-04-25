import asyncio
from dataclasses import dataclass
from typing import Any

from app.core.config import settings
from app.core.model_dependencies import ensure_model_dependencies, np
from app.exceptions import FaceExtractionError, ImageDownloadError
from app.schemas.face_compare import CompareRequest, CompareResponse
from app.services.face_analyzer import ExtractedFace, face_analyzer
from app.services.image_loader import image_loader


@dataclass(frozen=True)
class FrontImageCheckResult:
    matched: bool
    error: str | None = None


class FaceMatchService:
    async def compare(self, payload: CompareRequest) -> CompareResponse:
        ensure_model_dependencies()

        threshold = (
            payload.threshold if payload.threshold is not None else settings.face_match_threshold
        )
        required_matches = (
            payload.min_matches
            if payload.min_matches is not None
            else settings.face_match_min_matches
        )

        back_face = await self._extract_face_from_url(str(payload.back_image))
        front_results = await asyncio.gather(
            *[
                self._compare_front_image(name, url, back_face, threshold)
                for name, url in payload.front_image_urls().items()
            ]
        )
        matches_count = sum(1 for result in front_results if result.matched)

        return CompareResponse(
            user_id=payload.user_id,
            matched=matches_count >= required_matches,
        )

    async def _compare_front_image(
        self,
        name: str,
        url: str,
        back_face: ExtractedFace,
        threshold: float,
    ) -> FrontImageCheckResult:
        try:
            front_face = await self._extract_face_from_url(url)
            similarity = self._cosine_similarity(back_face.embedding, front_face.embedding)
            matched = similarity >= threshold

            return FrontImageCheckResult(matched=matched)
        except (ImageDownloadError, FaceExtractionError) as exc:
            return FrontImageCheckResult(matched=False, error=f"{name}:{exc}")
        except Exception as exc:
            return FrontImageCheckResult(
                matched=False,
                error=f"{name}:unexpected_error:{exc}",
            )

    @staticmethod
    async def _extract_face_from_url(url: str) -> ExtractedFace:
        image = await image_loader.download(url)
        return await face_analyzer.extract_main_face(image)

    @staticmethod
    def _cosine_similarity(a: Any, b: Any) -> float:
        a_norm = a / np.linalg.norm(a)
        b_norm = b / np.linalg.norm(b)
        return float(np.dot(a_norm, b_norm))


face_match_service = FaceMatchService()
