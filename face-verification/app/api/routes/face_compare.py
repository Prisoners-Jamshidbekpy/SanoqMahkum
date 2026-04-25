from fastapi import APIRouter, HTTPException

from app.exceptions import FaceExtractionError, ImageDownloadError, ServiceDependencyError
from app.schemas.face_compare import CompareRequest, CompareResponse
from app.services.face_matcher import face_match_service

router = APIRouter(tags=["face-compare"])


@router.post("/compare-faces", response_model=CompareResponse)
async def compare_faces(payload: CompareRequest) -> CompareResponse:
    try:
        return await face_match_service.compare(payload)
    except ServiceDependencyError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except ImageDownloadError as exc:
        raise HTTPException(status_code=400, detail=f"back_image:{exc}") from exc
    except FaceExtractionError as exc:
        raise HTTPException(status_code=422, detail=f"back_image:{exc}") from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"internal_error:{exc}") from exc
