from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.router import api_router
from app.core.config import settings
from app.exceptions import ServiceDependencyError
from app.services.face_analyzer import face_analyzer


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    try:
        await face_analyzer.load()
    except ServiceDependencyError as exc:
        print(f"Face model dependencies are not ready: {exc}")

    yield


def create_app() -> FastAPI:
    application = FastAPI(
        title=settings.app_name,
        description="Compares three front face images with one back/reference image.",
        version=settings.app_version,
        lifespan=lifespan,
    )
    application.include_router(api_router)
    return application


api = create_app()
