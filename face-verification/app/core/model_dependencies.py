from app.exceptions import ServiceDependencyError

try:
    import cv2
    import numpy as np
    from insightface.app import FaceAnalysis
except ImportError as exc:
    cv2 = None
    np = None
    FaceAnalysis = None
    model_import_error: ImportError | None = exc
else:
    model_import_error = None


def ensure_model_dependencies() -> None:
    if model_import_error is None:
        return

    missing_package = getattr(model_import_error, "name", str(model_import_error))
    raise ServiceDependencyError(f"missing_dependency:{missing_package}")
