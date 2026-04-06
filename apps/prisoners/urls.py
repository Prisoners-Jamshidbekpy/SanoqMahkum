from rest_framework.urls import path

from .api import GUINPrisonerListView

urlpatterns = [
    path("list/", GUINPrisonerListView.as_view(), name="guin-prisoner-list"),
]
