from typing import ClassVar

from django.utils.translation import activate
from django_filters.rest_framework import DjangoFilterBackend
from drf_yasg import openapi
from rest_framework import generics, status
from rest_framework.response import Response

from apps.common.api.created_at_params import CREATED_AT_RANGE_OPENAPI_PARAMETERS
from apps.prisoners.api.v1.GUINDash.serializers import PrisonerListSerializer
from apps.prisoners.api.v1.GUINDash.services import (
    get_prisoner_summary,
    normalize_language_code,
)
from apps.prisoners.filters.prisoner_filters import PrisonerFilter

PROPENSITY_QUERY_PARAMETER = openapi.Parameter(
    "propensity",
    openapi.IN_QUERY,
    type=openapi.TYPE_STRING,
    description="Moyillik (Propensity): ID yoki tarjima qilingan nom.",
)

HAS_PROPENSITY_QUERY_PARAMETER = openapi.Parameter(
    "has_propensity",
    openapi.IN_QUERY,
    type=openapi.TYPE_BOOLEAN,
    description="true bo'lsa moyilligi bor, false bo'lsa moyilligi yo'q mahkumlar.",
)

DISEASE_QUERY_PARAMETER = openapi.Parameter(
    "disease",
    openapi.IN_QUERY,
    type=openapi.TYPE_STRING,
    description="Kasallik: ID yoki tarjima qilingan nom.",
)

HAS_DISEASE_QUERY_PARAMETER = openapi.Parameter(
    "has_disease",
    openapi.IN_QUERY,
    type=openapi.TYPE_BOOLEAN,
    description="true bo'lsa kasalligi bor, false bo'lsa kasalligi yo'q mahkumlar.",
)

GUIN_LIST_PARAMETERS = [
    openapi.Parameter("lang", openapi.IN_QUERY, type=openapi.TYPE_STRING),
    openapi.Parameter("search", openapi.IN_QUERY, type=openapi.TYPE_STRING),
    openapi.Parameter("region", openapi.IN_QUERY, type=openapi.TYPE_STRING),
    openapi.Parameter("province", openapi.IN_QUERY, type=openapi.TYPE_STRING),
    openapi.Parameter("colony", openapi.IN_QUERY, type=openapi.TYPE_STRING),
    openapi.Parameter("place_object", openapi.IN_QUERY, type=openapi.TYPE_STRING),
    openapi.Parameter("object_type", openapi.IN_QUERY, type=openapi.TYPE_STRING),
    openapi.Parameter("status", openapi.IN_QUERY, type=openapi.TYPE_STRING),
    PROPENSITY_QUERY_PARAMETER,
    HAS_PROPENSITY_QUERY_PARAMETER,
    DISEASE_QUERY_PARAMETER,
    HAS_DISEASE_QUERY_PARAMETER,
    openapi.Parameter("gender", openapi.IN_QUERY, type=openapi.TYPE_STRING),
    openapi.Parameter("danger_level", openapi.IN_QUERY, type=openapi.TYPE_STRING),
    openapi.Parameter("smena", openapi.IN_QUERY, type=openapi.TYPE_STRING),
    openapi.Parameter("limit", openapi.IN_QUERY, type=openapi.TYPE_INTEGER),
    openapi.Parameter("offset", openapi.IN_QUERY, type=openapi.TYPE_INTEGER),
    *CREATED_AT_RANGE_OPENAPI_PARAMETERS,
]

MINTAQA_LIST_PARAMETERS = [
    openapi.Parameter("lang", openapi.IN_QUERY, type=openapi.TYPE_STRING),
    openapi.Parameter("search", openapi.IN_QUERY, type=openapi.TYPE_STRING),
    openapi.Parameter("province", openapi.IN_QUERY, type=openapi.TYPE_STRING),
    openapi.Parameter("colony", openapi.IN_QUERY, type=openapi.TYPE_STRING),
    openapi.Parameter("place_object", openapi.IN_QUERY, type=openapi.TYPE_STRING),
    openapi.Parameter("object_type", openapi.IN_QUERY, type=openapi.TYPE_STRING),
    openapi.Parameter("status", openapi.IN_QUERY, type=openapi.TYPE_STRING),
    PROPENSITY_QUERY_PARAMETER,
    HAS_PROPENSITY_QUERY_PARAMETER,
    DISEASE_QUERY_PARAMETER,
    HAS_DISEASE_QUERY_PARAMETER,
    openapi.Parameter("gender", openapi.IN_QUERY, type=openapi.TYPE_STRING),
    openapi.Parameter("danger_level", openapi.IN_QUERY, type=openapi.TYPE_STRING),
    openapi.Parameter("smena", openapi.IN_QUERY, type=openapi.TYPE_STRING),
    openapi.Parameter("limit", openapi.IN_QUERY, type=openapi.TYPE_INTEGER),
    openapi.Parameter("offset", openapi.IN_QUERY, type=openapi.TYPE_INTEGER),
    *CREATED_AT_RANGE_OPENAPI_PARAMETERS,
]

MANZIL_KOLONIYA_LIST_PARAMETERS = [
    openapi.Parameter("lang", openapi.IN_QUERY, type=openapi.TYPE_STRING),
    openapi.Parameter("search", openapi.IN_QUERY, type=openapi.TYPE_STRING),
    openapi.Parameter("place_object", openapi.IN_QUERY, type=openapi.TYPE_STRING),
    openapi.Parameter("object_type", openapi.IN_QUERY, type=openapi.TYPE_STRING),
    openapi.Parameter("status", openapi.IN_QUERY, type=openapi.TYPE_STRING),
    PROPENSITY_QUERY_PARAMETER,
    HAS_PROPENSITY_QUERY_PARAMETER,
    DISEASE_QUERY_PARAMETER,
    HAS_DISEASE_QUERY_PARAMETER,
    openapi.Parameter("gender", openapi.IN_QUERY, type=openapi.TYPE_STRING),
    openapi.Parameter("danger_level", openapi.IN_QUERY, type=openapi.TYPE_STRING),
    openapi.Parameter("smena", openapi.IN_QUERY, type=openapi.TYPE_STRING),
    openapi.Parameter("limit", openapi.IN_QUERY, type=openapi.TYPE_INTEGER),
    openapi.Parameter("offset", openapi.IN_QUERY, type=openapi.TYPE_INTEGER),
    *CREATED_AT_RANGE_OPENAPI_PARAMETERS,
]

OBJECT_LIST_PARAMETERS = [
    openapi.Parameter("lang", openapi.IN_QUERY, type=openapi.TYPE_STRING),
    openapi.Parameter("search", openapi.IN_QUERY, type=openapi.TYPE_STRING),
    openapi.Parameter("object_type", openapi.IN_QUERY, type=openapi.TYPE_STRING),
    openapi.Parameter("status", openapi.IN_QUERY, type=openapi.TYPE_STRING),
    PROPENSITY_QUERY_PARAMETER,
    HAS_PROPENSITY_QUERY_PARAMETER,
    DISEASE_QUERY_PARAMETER,
    HAS_DISEASE_QUERY_PARAMETER,
    openapi.Parameter("gender", openapi.IN_QUERY, type=openapi.TYPE_STRING),
    openapi.Parameter("danger_level", openapi.IN_QUERY, type=openapi.TYPE_STRING),
    openapi.Parameter("smena", openapi.IN_QUERY, type=openapi.TYPE_STRING),
    openapi.Parameter("limit", openapi.IN_QUERY, type=openapi.TYPE_INTEGER),
    openapi.Parameter("offset", openapi.IN_QUERY, type=openapi.TYPE_INTEGER),
    *CREATED_AT_RANGE_OPENAPI_PARAMETERS,
]


class APILanguageMixin:
    language_query_param = "lang"

    def initial(self, request, *args, **kwargs):
        requested_language = request.query_params.get(self.language_query_param)
        language_code = normalize_language_code(requested_language or request.LANGUAGE_CODE)
        activate(language_code)
        request.LANGUAGE_CODE = language_code
        return super().initial(request, *args, **kwargs)


class BasePrisonerListAPIView(APILanguageMixin, generics.ListAPIView):
    filter_backends: ClassVar = [DjangoFilterBackend]
    filterset_class = PrisonerFilter
    serializer_class = PrisonerListSerializer

    def get_base_queryset(self):
        raise NotImplementedError

    def get_queryset(self):
        prisoner_filter = self.filterset_class(
            data=self.request.query_params,
            queryset=self.get_base_queryset(),
            request=self.request,
        )
        return prisoner_filter.qs

    def list(self, request, *args, **kwargs):
        queryset = self.filter_queryset(self.get_queryset())
        summary = get_prisoner_summary(queryset)

        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            paginated_response = self.get_paginated_response(serializer.data)
            paginated_response.data.update(summary)
            return paginated_response

        serializer = self.get_serializer(queryset, many=True)
        return Response(
            {
                **summary,
                "results": serializer.data,
            },
            status=status.HTTP_200_OK,
        )
