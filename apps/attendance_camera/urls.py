from django.urls import path

from .views import AttendanceCameraCompareAPIView

urlpatterns = [
    path("compare/", AttendanceCameraCompareAPIView.as_view(), name="attendance-camera-compare"),
]
