from django.urls import path

from .api.v1.CalonyListEvent.views import ManzilKoloniyaHumanDetectionEventListView
from .api.v1.GuinListEvent.views import GuinHumanDetectionEventListView
from .api.v1.MintaqaListEvent.views import MintaqaHumanDetectionEventListView
from .api.v1.ObjectListEvent.views import ObjectHumanDetectionEventListView
from .views import (
    CameraDeviceListAPIView,
    CameraEventWebhookAPIView,
    # HumanDetectionNotificationAPIView,
    RealHumanDetectionNotificationAPIView,
)

urlpatterns = [
    path("devices/", CameraDeviceListAPIView.as_view(), name="camera-device-list"),
    path("guin/events/", GuinHumanDetectionEventListView.as_view(), name="camera-guin-events-list"),
    path(
        "mintaqa/events/",
        MintaqaHumanDetectionEventListView.as_view(),
        name="camera-mintaqa-events-list",
    ),
    path(
        "manzil-koloniya/events/",
        ManzilKoloniyaHumanDetectionEventListView.as_view(),
        name="camera-manzil-koloniya-events-list",
    ),
    path(
        "object/events/",
        ObjectHumanDetectionEventListView.as_view(),
        name="camera-object-events-list",
    ),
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
