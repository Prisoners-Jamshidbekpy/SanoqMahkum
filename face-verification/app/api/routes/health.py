from fastapi import APIRouter

router = APIRouter(tags=["health"])


@router.get("/")
async def root() -> dict[str, object]:
    return {
        "service": "Face Match Service",
        "status": "ok",
        "docs": "/docs",
        "health": "/health",
        "compare_faces": "POST /compare-faces",
    }


@router.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}
