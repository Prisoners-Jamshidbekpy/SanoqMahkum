"""Barcha joylashuv autocomplete marshrutlari — faqat shu fayl."""

from django.urls import path

from . import views

app_name = "common_autocomplete"

urlpatterns = [
    path("region/", views.RegionAutocompleteView.as_view(), name="region"),
    path("province/", views.ProvinceAutocompleteView.as_view(), name="province"),
    path("colony/", views.ColonyAutocompleteView.as_view(), name="colony"),
    path(
        "contract-object/", views.ContractObjectAutocompleteView.as_view(), name="contract-object"
    ),
]
