from typing import ClassVar

from django_filters.rest_framework import DjangoFilterBackend
from drf_yasg import openapi
from drf_yasg.utils import swagger_auto_schema
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.employes.permissions import IsManzilKoloniyaDashboardUser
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

COLONY_SCOPED_PARAMETERS = [
    openapi.Parameter("lang", openapi.IN_QUERY, type=openapi.TYPE_STRING),
    openapi.Parameter("search", openapi.IN_QUERY, type=openapi.TYPE_STRING),
    openapi.Parameter("place_object", openapi.IN_QUERY, type=openapi.TYPE_STRING),
    openapi.Parameter("object_type", openapi.IN_QUERY, type=openapi.TYPE_STRING),
    openapi.Parameter("status", openapi.IN_QUERY, type=openapi.TYPE_STRING),
    openapi.Parameter("gender", openapi.IN_QUERY, type=openapi.TYPE_STRING),
    openapi.Parameter("danger_level", openapi.IN_QUERY, type=openapi.TYPE_STRING),
    openapi.Parameter("smena", openapi.IN_QUERY, type=openapi.TYPE_STRING),
    openapi.Parameter("active_prisoner", openapi.IN_QUERY, type=openapi.TYPE_BOOLEAN),
]


class ManzilKoloniyaDashboardBaseAPIView(APIView):
    permission_classes: ClassVar = [IsAuthenticated, IsManzilKoloniyaDashboardUser]
    filter_backends: ClassVar = [DjangoFilterBackend]
    filterset_class = PrisonerFilter

    def get_filtered_queryset(self):
        queryset = Prisoner._default_manager.filter(
            active_prisoner=True,
            colony_id=self.request.user.colony_id,
        )
        if self.request.user.object_id:
            queryset = queryset.filter(place_object_id=self.request.user.object_id)
        prisoner_filter = self.filterset_class(
            data=self.request.query_params,
            queryset=queryset,
            request=self.request,
        )
        return prisoner_filter.qs

    def get_language_code(self):
        return normalize_language_code(self.request.query_params.get("lang"))


class ManzilKoloniyaDashboardGenderView(ManzilKoloniyaDashboardBaseAPIView):
    @swagger_auto_schema(
        operation_summary="Manzil koloniya dashboard gender count",
        operation_description=(
            "Foydalanuvchining o'z manzil koloniya scope'i bo'yicha gender statistikasi."
        ),
        manual_parameters=COLONY_SCOPED_PARAMETERS,
        responses={200: DashboardGenderCountSerializer},
        tags=["Manzil Koloniya prisoners Dashboard"],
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


class ManzilKoloniyaDashboardByStatusCountView(ManzilKoloniyaDashboardBaseAPIView):
    @swagger_auto_schema(
        operation_summary="Manzil koloniya dashboard status count",
        operation_description=(
            "Foydalanuvchining o'z manzil koloniya scope'i bo'yicha status statistikasi."
        ),
        manual_parameters=COLONY_SCOPED_PARAMETERS,
        responses={200: DashboardStatusCountSerializer},
        tags=["Manzil Koloniya prisoners Dashboard"],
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


class ManzilKoloniyaDashboardByObjectTypeCountView(ManzilKoloniyaDashboardBaseAPIView):
    @swagger_auto_schema(
        operation_summary="Manzil koloniya dashboard object type count",
        operation_description=(
            "Foydalanuvchining o'z manzil koloniya scope'i bo'yicha object type statistikasi."
        ),
        manual_parameters=COLONY_SCOPED_PARAMETERS,
        responses={200: DashboardObjectTypeCountSerializer},
        tags=["Manzil Koloniya prisoners Dashboard"],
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


class ManzilKoloniyaDashboardByDiseaseCountView(ManzilKoloniyaDashboardBaseAPIView):
    @swagger_auto_schema(
        operation_summary="Manzil koloniya dashboard disease count",
        operation_description=(
            "Foydalanuvchining o'z manzil koloniya scope'i bo'yicha disease statistikasi."
        ),
        manual_parameters=COLONY_SCOPED_PARAMETERS,
        responses={200: DashboardDiseaseCountSerializer},
        tags=["Manzil Koloniya prisoners Dashboard"],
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


class ManzilKoloniyaDashboardByDisabilityCountView(ManzilKoloniyaDashboardBaseAPIView):
    @swagger_auto_schema(
        operation_summary="Manzil koloniya dashboard disability count",
        operation_description=(
            "Foydalanuvchining o'z manzil koloniya scope'i bo'yicha disability statistikasi."
        ),
        manual_parameters=COLONY_SCOPED_PARAMETERS,
        responses={200: DashboardDisabilityCountSerializer},
        tags=["Manzil Koloniya prisoners Dashboard"],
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
