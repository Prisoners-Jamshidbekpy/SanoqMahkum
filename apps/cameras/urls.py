from django.urls import path

from .views import CameraDeviceListAPIView, HumanDetectionNotificationAPIView

urlpatterns = [
    path("devices/", CameraDeviceListAPIView.as_view(), name="camera-device-list"),
    path(
        "human-detection-events/unread/",
        HumanDetectionNotificationAPIView.as_view(),
        name="camera-human-detection-unread",
    ),
]
