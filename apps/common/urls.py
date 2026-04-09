from django.urls import path

from .api import (
    ColonyListAPIView,
    ColonyRetrieveAPIView,
    ObjectListAPIView,
    ObjectRetrieveAPIView,
    ObjectTypeListAPIView,
    ObjectTypeRetrieveAPIView,
    ProvinceListAPIView,
    ProvinceRetrieveAPIView,
    RegionListAPIView,
    RegionRetrieveAPIView,
)

urlpatterns = [
    path("guin/dashboard/regions/", RegionListAPIView.as_view(), name="common-region-list"),
    path(
        "guin/dashboard/regions/<int:pk>/",
        RegionRetrieveAPIView.as_view(),
        name="common-region-detail",
    ),
    path(
        "guin/dashboard/provinces/",
        ProvinceListAPIView.as_view(),
        name="common-province-list",
    ),
    path(
        "guin/dashboard/provinces/<int:pk>/",
        ProvinceRetrieveAPIView.as_view(),
        name="common-province-detail",
    ),
    path(
        "guin/dashboard/colonies/",
        ColonyListAPIView.as_view(),
        name="common-colony-list",
    ),
    path(
        "guin/dashboard/colonies/<int:pk>/",
        ColonyRetrieveAPIView.as_view(),
        name="common-colony-detail",
    ),
    path(
        "guin/dashboard/object-types/",
        ObjectTypeListAPIView.as_view(),
        name="common-object-type-list",
    ),
    path(
        "guin/dashboard/object-types/<int:pk>/",
        ObjectTypeRetrieveAPIView.as_view(),
        name="common-object-type-detail",
    ),
    path("guin/dashboard/objects/", ObjectListAPIView.as_view(), name="common-object-list"),
    path(
        "guin/dashboard/objects/<int:pk>/",
        ObjectRetrieveAPIView.as_view(),
        name="common-object-detail",
    ),
]
