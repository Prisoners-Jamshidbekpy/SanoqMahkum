class ImageDownloadError(Exception):
    """Raised when a remote image cannot be downloaded or decoded."""


class FaceExtractionError(Exception):
    """Raised when a face cannot be extracted from an image."""


class ServiceDependencyError(Exception):
    """Raised when model/runtime dependencies are not installed correctly."""
