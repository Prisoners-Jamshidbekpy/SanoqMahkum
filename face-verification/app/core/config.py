import os
from functools import lru_cache

from pydantic import BaseModel, Field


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


class Settings(BaseModel):
    app_name: str = "Face Match Service"
    app_version: str = "1.0.0"
    insightface_model: str = Field(
        default_factory=lambda: os.getenv("INSIGHTFACE_MODEL", "buffalo_l")
    )
    detection_size: int = Field(
        default_factory=lambda: _env_int("DETECTION_SIZE", 640, minimum=320)
    )
    face_match_threshold: float = Field(
        default_factory=lambda: _env_float(
            "FACE_MATCH_THRESHOLD",
            0.50,
            minimum=0,
            maximum=1,
        )
    )
    face_match_min_matches: int = Field(
        default_factory=lambda: _env_int(
            "FACE_MATCH_MIN_MATCHES",
            2,
            minimum=2,
            maximum=3,
        )
    )
    image_download_timeout: int = Field(
        default_factory=lambda: _env_int("IMAGE_DOWNLOAD_TIMEOUT", 15, minimum=1)
    )
    max_image_bytes: int = Field(
        default_factory=lambda: _env_int(
            "MAX_IMAGE_BYTES",
            10 * 1024 * 1024,
            minimum=1024,
        )
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
