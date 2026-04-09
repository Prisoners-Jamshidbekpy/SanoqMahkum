from rest_framework.urls import path

from .api import GUINPrisonerListView
from .api.v1.GuinDashboard.views import (
    GUINDashboardbyDisabilityCountView,
    GUINDashboardbyDiseaseCountView,
    GUINDashboardbyObjectTypeCountView,
    GUINDashboardbyStatusCountView,
    GUINDashboardGenderView,
)

urlpatterns = [
    path("list/", GUINPrisonerListView.as_view(), name="guin-prisoner-list"),
    path(
        "guin/dashboard/gender/",
        GUINDashboardGenderView.as_view(),
        name="guin-dashboard-gender",
    ),
    path(
        "guin/dashboard/status/",
        GUINDashboardbyStatusCountView.as_view(),
        name="guin-dashboard-status",
    ),
    path(
        "guin/dashboard/object-type/",
        GUINDashboardbyObjectTypeCountView.as_view(),
        name="guin-dashboard-object-type",
    ),
    path(
        "guin/dashboard/disease/",
        GUINDashboardbyDiseaseCountView.as_view(),
        name="guin-dashboard-disease",
    ),
    path(
        "guin/dashboard/disability/",
        GUINDashboardbyDisabilityCountView.as_view(),
        name="guin-dashboard-disability",
    ),
]
