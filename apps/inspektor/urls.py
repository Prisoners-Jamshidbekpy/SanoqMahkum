from django.urls import path

from .camera_views import (
    InspectorCameraListAPIView,
    InspectorCameraStreamURLAPIView,
    InspectorHumanDetectionEventListAPIView,
)
from .views import (
    InspectorAttendanceObjectDashboardAPIView,
    InspectorAttendancePrisonerDashboardAPIView,
    InspectorAvailableObjectListAPIView,
    InspectorColonyAPIView,
    InspectorDashboardDisabilityAPIView,
    InspectorDashboardDiseaseAPIView,
    InspectorDashboardGenderAPIView,
    InspectorDashboardObjectTypeAPIView,
    InspectorDashboardStatusAPIView,
    InspectorLoginAPIView,
    InspectorLogoutAPIView,
    InspectorObjectListAPIView,
    InspectorObjectRetrieveAPIView,
    InspectorObjectSelectionAPIView,
    InspectorObjectTypeListAPIView,
    InspectorObjectTypeRetrieveAPIView,
    InspectorPrisonerListAPIView,
    InspectorProfileAPIView,
    InspectorRoleSelectionAPIView,
)

urlpatterns = [
    path("login/", InspectorLoginAPIView.as_view(), name="inspektor-login"),
    path("logout/", InspectorLogoutAPIView.as_view(), name="inspektor-logout"),
    path("profile/", InspectorProfileAPIView.as_view(), name="inspektor-profile"),
    path("select-role/", InspectorRoleSelectionAPIView.as_view(), name="inspektor-select-role"),
    path(
        "select-object/", InspectorObjectSelectionAPIView.as_view(), name="inspektor-select-object"
    ),
    path(
        "available-objects/",
        InspectorAvailableObjectListAPIView.as_view(),
        name="inspektor-available-objects",
    ),
    path("common/colony/", InspectorColonyAPIView.as_view(), name="inspektor-common-colony"),
    path(
        "common/object-types/",
        InspectorObjectTypeListAPIView.as_view(),
        name="inspektor-common-object-types",
    ),
    path(
        "common/object-types/<int:pk>/",
        InspectorObjectTypeRetrieveAPIView.as_view(),
        name="inspektor-common-object-type-detail",
    ),
    path("common/objects/", InspectorObjectListAPIView.as_view(), name="inspektor-common-objects"),
    path(
        "common/objects/<int:pk>/",
        InspectorObjectRetrieveAPIView.as_view(),
        name="inspektor-common-object-detail",
    ),
    path("prisoners/", InspectorPrisonerListAPIView.as_view(), name="inspektor-prisoners"),
    path(
        "dashboard/gender/",
        InspectorDashboardGenderAPIView.as_view(),
        name="inspektor-dashboard-gender",
    ),
    path(
        "dashboard/status/",
        InspectorDashboardStatusAPIView.as_view(),
        name="inspektor-dashboard-status",
    ),
    path(
        "dashboard/object-types/",
        InspectorDashboardObjectTypeAPIView.as_view(),
        name="inspektor-dashboard-object-types",
    ),
    path(
        "dashboard/diseases/",
        InspectorDashboardDiseaseAPIView.as_view(),
        name="inspektor-dashboard-diseases",
    ),
    path(
        "dashboard/disabilities/",
        InspectorDashboardDisabilityAPIView.as_view(),
        name="inspektor-dashboard-disabilities",
    ),
    path(
        "attendance/object-level/",
        InspectorAttendanceObjectDashboardAPIView.as_view(),
        name="inspektor-attendance-object-level",
    ),
    path(
        "attendance/prisoner-level/",
        InspectorAttendancePrisonerDashboardAPIView.as_view(),
        name="inspektor-attendance-prisoner-level",
    ),
    path(
        "cameras/events/",
        InspectorHumanDetectionEventListAPIView.as_view(),
        name="inspektor-camera-events-list",
    ),
    path(
        "cameras/devices/",
        InspectorCameraListAPIView.as_view(),
        name="inspektor-camera-devices-list",
    ),
    path(
        "cameras/devices/<int:pk>/stream-url/",
        InspectorCameraStreamURLAPIView.as_view(),
        name="inspektor-camera-stream-url",
    ),
]
