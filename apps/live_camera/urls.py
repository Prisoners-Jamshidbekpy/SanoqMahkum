from django.urls import path

from .views import (
    CameraLiveURLAPIView,
    GuinCameraListAPIView,
    ManzilKoloniyaCameraListAPIView,
    MintaqaCameraListAPIView,
    ObjectCameraListAPIView,
    StopCameraStreamAPIView,
)

urlpatterns = [
    path("object-cameras/", ObjectCameraListAPIView.as_view(), name="live-camera-object-list"),
    path(
        "manzil-koloniya-cameras/",
        ManzilKoloniyaCameraListAPIView.as_view(),
        name="live-camera-manzil-koloniya-list",
    ),
    path("mintaqa-cameras/", MintaqaCameraListAPIView.as_view(), name="live-camera-mintaqa-list"),
    path("guin-cameras/", GuinCameraListAPIView.as_view(), name="live-camera-guin-list"),
    path(
        "cameras/<int:pk>/stream-url/",
        CameraLiveURLAPIView.as_view(),
        name="live-camera-stream-url",
    ),
    path("stop-stream/", StopCameraStreamAPIView.as_view(), name="live-camera-stop-stream"),
]
