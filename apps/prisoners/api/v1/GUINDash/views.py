from typing import ClassVar

from django.utils.translation import activate
from django_filters.rest_framework import DjangoFilterBackend
from drf_yasg import openapi
from drf_yasg.utils import swagger_auto_schema
from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.common.api.created_at_params import CREATED_AT_RANGE_OPENAPI_PARAMETERS
from apps.employes.permissions import IsGuinOrSuperAdmin
from apps.prisoners.api.v1.prisoner_list_base import PROPENSITY_QUERY_PARAMETER
from apps.prisoners.filters.prisoner_filters import PrisonerFilter

from .serializers import PrisonerListSerializer
from .services import (
    get_prisoner_list_queryset,
    get_prisoner_summary,
    normalize_language_code,
)


class APILanguageMixin:
    language_query_param = "lang"

    def initial(self, request, *args, **kwargs):
        requested_language = request.query_params.get(self.language_query_param)
        language_code = normalize_language_code(requested_language or request.LANGUAGE_CODE)
        activate(language_code)
        request.LANGUAGE_CODE = language_code
        return super().initial(request, *args, **kwargs)


class GUINPrisonerListAPIView(APILanguageMixin, generics.ListAPIView):
    filter_backends: ClassVar = [DjangoFilterBackend]
    filterset_class = PrisonerFilter
    permission_classes: ClassVar = [IsAuthenticated, IsGuinOrSuperAdmin]
    serializer_class = PrisonerListSerializer

    def get_queryset(self):
        return get_prisoner_list_queryset()

    @swagger_auto_schema(
        operation_summary="Active prisoners list",
        operation_description=(
            "Faol mahkumlar ro'yxatini qaytaradi. "
            "Natijadagi related `name` maydonlari aktiv API tiliga mos qaytadi.\n\n"
            "Tilni 2 xil usulda boshqarish mumkin:\n"
            "- URL prefiksi orqali: `/uz/`, `/uz-cyrl/`, `/ru/`\n"
            "- yoki `?lang=uz`, `?lang=uz-cyrl`, `?lang=ru`\n\n"
            "Filterlarda `region`, `province`, `colony`, `place_object`, `object_type`, "
            "`status` uchun ID yoki tarjima qilingan nom yuborish mumkin."
        ),
        manual_parameters=[
            openapi.Parameter("lang", openapi.IN_QUERY, type=openapi.TYPE_STRING),
            openapi.Parameter("search", openapi.IN_QUERY, type=openapi.TYPE_STRING),
            openapi.Parameter("region", openapi.IN_QUERY, type=openapi.TYPE_STRING),
            openapi.Parameter("province", openapi.IN_QUERY, type=openapi.TYPE_STRING),
            openapi.Parameter("colony", openapi.IN_QUERY, type=openapi.TYPE_STRING),
            openapi.Parameter("place_object", openapi.IN_QUERY, type=openapi.TYPE_STRING),
            openapi.Parameter("object_type", openapi.IN_QUERY, type=openapi.TYPE_STRING),
            openapi.Parameter("status", openapi.IN_QUERY, type=openapi.TYPE_STRING),
            PROPENSITY_QUERY_PARAMETER,
            openapi.Parameter("gender", openapi.IN_QUERY, type=openapi.TYPE_STRING),
            openapi.Parameter("danger_level", openapi.IN_QUERY, type=openapi.TYPE_STRING),
            openapi.Parameter("smena", openapi.IN_QUERY, type=openapi.TYPE_STRING),
            openapi.Parameter("limit", openapi.IN_QUERY, type=openapi.TYPE_INTEGER),
            openapi.Parameter("offset", openapi.IN_QUERY, type=openapi.TYPE_INTEGER),
            *CREATED_AT_RANGE_OPENAPI_PARAMETERS,
        ],
        tags=["GUIN Dashboard"],
    )
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)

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


GUINPrisonerListView = GUINPrisonerListAPIView

__all__ = ["GUINPrisonerListAPIView", "GUINPrisonerListView"]
