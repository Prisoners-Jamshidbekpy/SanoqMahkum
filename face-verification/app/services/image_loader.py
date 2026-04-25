import asyncio
from typing import Any

import httpx

from app.core.config import settings
from app.core.model_dependencies import cv2, ensure_model_dependencies, np
from app.exceptions import ImageDownloadError


class ImageLoader:
    async def download(self, url: str) -> Any:
        ensure_model_dependencies()

        data = await self._download_bytes(url)
        return await asyncio.to_thread(self._decode_image, data)

    async def _download_bytes(self, url: str) -> bytes:
        timeout = httpx.Timeout(settings.image_download_timeout)
        headers = {"User-Agent": "face-match-service/1.0"}

        try:
            async with (
                httpx.AsyncClient(timeout=timeout, follow_redirects=True) as client,
                client.stream("GET", url, headers=headers) as response,
            ):
                if response.status_code >= 400:
                    raise ImageDownloadError(f"http_error_{response.status_code}")

                self._validate_content_length(response.headers.get("Content-Length"))

                data = bytearray()
                async for chunk in response.aiter_bytes():
                    data.extend(chunk)
                    if len(data) > settings.max_image_bytes:
                        raise ImageDownloadError("image_too_large")

                return bytes(data)
        except httpx.TimeoutException as exc:
            raise ImageDownloadError("download_timeout") from exc
        except httpx.RequestError as exc:
            raise ImageDownloadError(f"url_error_{exc}") from exc

    @staticmethod
    def _validate_content_length(content_length: str | None) -> None:
        if not content_length:
            return

        try:
            size = int(content_length)
        except ValueError:
            return

        if size > settings.max_image_bytes:
            raise ImageDownloadError("image_too_large")

    @staticmethod
    def _decode_image(data: bytes) -> Any:
        if len(data) > settings.max_image_bytes:
            raise ImageDownloadError("image_too_large")

        image_array = np.frombuffer(data, dtype=np.uint8)
        image = cv2.imdecode(image_array, cv2.IMREAD_COLOR)
        if image is None:
            raise ImageDownloadError("invalid_image")

        return image


image_loader = ImageLoader()
