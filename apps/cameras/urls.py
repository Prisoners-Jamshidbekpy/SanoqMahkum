from django.urls import path

from .views import (
    CameraDeviceListAPIView,
    CameraEventWebhookAPIView,
    # HumanDetectionNotificationAPIView,
    RealHumanDetectionNotificationAPIView,
)

urlpatterns = [
    path("devices/", CameraDeviceListAPIView.as_view(), name="camera-device-list"),
    path("event/", CameraEventWebhookAPIView.as_view(), name="camera-event-webhook"),
    # path(
    #     "human-detection-events/unread/",
    #     HumanDetectionNotificationAPIView.as_view(),
    #     name="camera-human-detection-unread",
    # ),
    path(
        "human-detection-events/unread/",
        RealHumanDetectionNotificationAPIView.as_view(),
        name="camera-human-detection-real-unread",
    ),
]
