from rest_framework.urls import path

from .api import GUINPrisonerListView
from .api.v1.GuinDashboard.views import GUINDashboardGenderView

urlpatterns = [
    path("list/", GUINPrisonerListView.as_view(), name="guin-prisoner-list"),
    path("guin/dashboard/gender/", GUINDashboardGenderView.as_view(), name="guin-dashboard-gender"),
]
