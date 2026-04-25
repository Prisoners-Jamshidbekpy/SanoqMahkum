from django.urls import path

from .api.v1 import (
    FaceIDEventWebhookAPIView,
    GUINAttendanceObjectDashboardView,
    GUINAttendancePrisonerDashboardView,
    ManzilKoloniyaAttendanceObjectDashboardView,
    ManzilKoloniyaAttendancePrisonerDashboardView,
    MintaqaAttendanceObjectDashboardView,
    MintaqaAttendancePrisonerDashboardView,
    ObjectAttendanceObjectDashboardView,
    ObjectAttendancePrisonerDashboardView,
)

urlpatterns = [
    path("faceid/events/", FaceIDEventWebhookAPIView.as_view(), name="attendance-faceid-events"),
    path(
        "guin/dashboard/object-level/",
        GUINAttendanceObjectDashboardView.as_view(),
        name="attendance-guin-object-level",
    ),
    path(
        "guin/dashboard/prisoner-level/",
        GUINAttendancePrisonerDashboardView.as_view(),
        name="attendance-guin-prisoner-level",
    ),
    path(
        "mintaqa/dashboard/object-level/",
        MintaqaAttendanceObjectDashboardView.as_view(),
        name="attendance-mintaqa-object-level",
    ),
    path(
        "mintaqa/dashboard/prisoner-level/",
        MintaqaAttendancePrisonerDashboardView.as_view(),
        name="attendance-mintaqa-prisoner-level",
    ),
    path(
        "manzil-koloniya/dashboard/object-level/",
        ManzilKoloniyaAttendanceObjectDashboardView.as_view(),
        name="attendance-manzil-koloniya-object-level",
    ),
    path(
        "manzil-koloniya/dashboard/prisoner-level/",
        ManzilKoloniyaAttendancePrisonerDashboardView.as_view(),
        name="attendance-manzil-koloniya-prisoner-level",
    ),
    path(
        "object/dashboard/object-level/",
        ObjectAttendanceObjectDashboardView.as_view(),
        name="attendance-object-object-level",
    ),
    path(
        "object/dashboard/prisoner-level/",
        ObjectAttendancePrisonerDashboardView.as_view(),
        name="attendance-object-prisoner-level",
    ),
]
