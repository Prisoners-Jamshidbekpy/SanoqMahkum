from typing import ClassVar

from django_filters.rest_framework import DjangoFilterBackend
from drf_yasg import openapi
from drf_yasg.utils import swagger_auto_schema
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.employes.permissions import IsObjectDashboardUser
from apps.prisoners.api.v1.GuinDashboard.serializers import (
    DashboardDisabilityCountSerializer,
    DashboardDiseaseCountSerializer,
    DashboardGenderCountSerializer,
    DashboardObjectTypeCountSerializer,
    DashboardStatusCountSerializer,
)
from apps.prisoners.api.v1.GuinDashboard.services import (
    get_disability_breakdown,
    get_disease_breakdown,
    get_object_type_breakdown,
    get_status_breakdown,
    normalize_language_code,
)
from apps.prisoners.filters.prisoner_filters import PrisonerFilter
from apps.prisoners.models import Prisoner

OBJECT_SCOPED_PARAMETERS = [
    openapi.Parameter("lang", openapi.IN_QUERY, type=openapi.TYPE_STRING),
    openapi.Parameter("search", openapi.IN_QUERY, type=openapi.TYPE_STRING),
    openapi.Parameter("object_type", openapi.IN_QUERY, type=openapi.TYPE_STRING),
    openapi.Parameter("status", openapi.IN_QUERY, type=openapi.TYPE_STRING),
    openapi.Parameter("gender", openapi.IN_QUERY, type=openapi.TYPE_STRING),
    openapi.Parameter("danger_level", openapi.IN_QUERY, type=openapi.TYPE_STRING),
    openapi.Parameter("smena", openapi.IN_QUERY, type=openapi.TYPE_STRING),
    openapi.Parameter("active_prisoner", openapi.IN_QUERY, type=openapi.TYPE_BOOLEAN),
]


class ObjectDashboardBaseAPIView(APIView):
    permission_classes: ClassVar = [IsAuthenticated, IsObjectDashboardUser]
    filter_backends: ClassVar = [DjangoFilterBackend]
    filterset_class = PrisonerFilter

    def get_filtered_queryset(self):
        prisoner_filter = self.filterset_class(
            data=self.request.query_params,
            queryset=Prisoner._default_manager.filter(
                active_prisoner=True,
                place_object_id=self.request.user.object_id,
            ),
            request=self.request,
        )
        return prisoner_filter.qs

    def get_language_code(self):
        return normalize_language_code(self.request.query_params.get("lang"))


class ObjectDashboardGenderView(ObjectDashboardBaseAPIView):
    @swagger_auto_schema(
        operation_summary="Object dashboard gender count",
        operation_description=(
            "Foydalanuvchining o'z object scope'i bo'yicha gender statistikasi."
        ),
        manual_parameters=OBJECT_SCOPED_PARAMETERS,
        responses={200: DashboardGenderCountSerializer},
        tags=["Object prisoners Dashboard"],
    )
    def get(self, request):
        objects = self.get_filtered_queryset()
        male_count = objects.filter(gender="MALE").count()
        female_count = objects.filter(gender="FEMALE").count()
        total_count = objects.count()
        return Response(
            {
                "male_count": male_count,
                "female_count": female_count,
                "male_prosentage": (male_count / total_count) * 100 if total_count else 0,
                "female_prosentage": (female_count / total_count) * 100 if total_count else 0,
                "total_count": total_count,
            },
            status=200,
        )


class ObjectDashboardByStatusCountView(ObjectDashboardBaseAPIView):
    @swagger_auto_schema(
        operation_summary="Object dashboard status count",
        operation_description=(
            "Foydalanuvchining o'z object scope'i bo'yicha status statistikasi."
        ),
        manual_parameters=OBJECT_SCOPED_PARAMETERS,
        responses={200: DashboardStatusCountSerializer},
        tags=["Object prisoners Dashboard"],
    )
    def get(self, request):
        objects = self.get_filtered_queryset()
        return Response(
            {
                "count": objects.count(),
                "items": get_status_breakdown(objects, language_code=self.get_language_code()),
            },
            status=200,
        )


class ObjectDashboardByObjectTypeCountView(ObjectDashboardBaseAPIView):
    @swagger_auto_schema(
        operation_summary="Object dashboard object type count",
        operation_description=(
            "Foydalanuvchining o'z object scope'i bo'yicha object type statistikasi."
        ),
        manual_parameters=OBJECT_SCOPED_PARAMETERS,
        responses={200: DashboardObjectTypeCountSerializer},
        tags=["Object prisoners Dashboard"],
    )
    def get(self, request):
        objects = self.get_filtered_queryset()
        return Response(
            {
                "count": objects.count(),
                "items": get_object_type_breakdown(objects, language_code=self.get_language_code()),
            },
            status=200,
        )


class ObjectDashboardByDiseaseCountView(ObjectDashboardBaseAPIView):
    @swagger_auto_schema(
        operation_summary="Object dashboard disease count",
        operation_description=(
            "Foydalanuvchining o'z object scope'i bo'yicha disease statistikasi."
        ),
        manual_parameters=OBJECT_SCOPED_PARAMETERS,
        responses={200: DashboardDiseaseCountSerializer},
        tags=["Object prisoners Dashboard"],
    )
    def get(self, request):
        objects = self.get_filtered_queryset()
        return Response(
            {
                "count": objects.distinct().count(),
                "items": get_disease_breakdown(objects, language_code=self.get_language_code()),
            },
            status=200,
        )


class ObjectDashboardByDisabilityCountView(ObjectDashboardBaseAPIView):
    @swagger_auto_schema(
        operation_summary="Object dashboard disability count",
        operation_description=(
            "Foydalanuvchining o'z object scope'i bo'yicha disability statistikasi."
        ),
        manual_parameters=OBJECT_SCOPED_PARAMETERS,
        responses={200: DashboardDisabilityCountSerializer},
        tags=["Object prisoners Dashboard"],
    )
    def get(self, request):
        objects = self.get_filtered_queryset()
        return Response(
            {
                "count": objects.count(),
                "items": get_disability_breakdown(objects, language_code=self.get_language_code()),
            },
            status=200,
        )
