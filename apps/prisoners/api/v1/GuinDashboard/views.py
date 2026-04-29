from typing import ClassVar

from django_filters.rest_framework import DjangoFilterBackend
from drf_yasg import openapi
from drf_yasg.utils import swagger_auto_schema
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.employes.permissions import IsGuinOrSuperAdmin
from apps.prisoners.filters.prisoner_filters import PrisonerFilter
from apps.prisoners.models import Prisoner

from .serializers import (
    DashboardDisabilityCountSerializer,
    DashboardDiseaseCountSerializer,
    DashboardGenderCountSerializer,
    DashboardObjectTypeCountSerializer,
    DashboardStatusCountSerializer,
)
from .services import (
    get_disability_breakdown,
    get_disease_breakdown,
    get_object_type_breakdown,
    get_status_breakdown,
    normalize_language_code,
)


# Dashboard uchun gender bo'yicha statistikani qaytaruvchi view
class GUINDashboardGenderView(APIView):
    permission_classes: ClassVar = [IsAuthenticated, IsGuinOrSuperAdmin]
    # permission_classes: ClassVar = []
    filter_backends: ClassVar = [DjangoFilterBackend]
    filterset_class = PrisonerFilter

    @swagger_auto_schema(
        operation_summary="Dashboard gender count",
        operation_description=(
            "Mahkumlar sonini jins bo'yicha qaytaradi. "
            "Erkaklar, ayollar, jami son va foizlar alohida ko'rsatiladi."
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
            openapi.Parameter("gender", openapi.IN_QUERY, type=openapi.TYPE_STRING),
            openapi.Parameter("danger_level", openapi.IN_QUERY, type=openapi.TYPE_STRING),
            openapi.Parameter("smena", openapi.IN_QUERY, type=openapi.TYPE_STRING),
            openapi.Parameter("active_prisoner", openapi.IN_QUERY, type=openapi.TYPE_BOOLEAN),
        ],
        responses={200: DashboardGenderCountSerializer},
        tags=["GUIN prisoners Dashboard"],
    )
    def get(self, request):
        objects = Prisoner._default_manager.filter(active_prisoner=True)
        prisoner_filter = self.filterset_class(
            data=request.query_params,
            queryset=objects,
            request=request,
        )
        objects = prisoner_filter.qs

        male_count = objects.filter(gender="MALE").count()
        female_count = objects.filter(gender="FEMALE").count()
        total_count = objects.count()
        male_prosentage = (male_count / total_count) * 100 if total_count else 0
        female_prosentage = (female_count / total_count) * 100 if total_count else 0

        data = {
            "male_count": male_count,
            "female_count": female_count,
            "male_prosentage": male_prosentage,
            "female_prosentage": female_prosentage,
            "total_count": total_count,
        }
        return Response(data, status=200)


# Dashboard uchun status bo'yicha statistikani qaytaruvchi view
class GUINDashboardbyStatusCountView(APIView):
    permission_classes: ClassVar = [IsAuthenticated, IsGuinOrSuperAdmin]
    # permission_classes: ClassVar = []
    filter_backends: ClassVar = [DjangoFilterBackend]
    filterset_class = PrisonerFilter

    @swagger_auto_schema(
        operation_summary="Dashboard status count",
        operation_description=(
            "Mahkumlar sonini statuslar bo'yicha guruhlab qaytaradi. "
            "Har bir status uchun erkaklar, ayollar va jami son alohida ko'rsatiladi. "
            "Status nomi aktiv API tiliga mos qaytadi."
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
            openapi.Parameter("gender", openapi.IN_QUERY, type=openapi.TYPE_STRING),
            openapi.Parameter("danger_level", openapi.IN_QUERY, type=openapi.TYPE_STRING),
            openapi.Parameter("smena", openapi.IN_QUERY, type=openapi.TYPE_STRING),
            openapi.Parameter("active_prisoner", openapi.IN_QUERY, type=openapi.TYPE_BOOLEAN),
        ],
        responses={200: DashboardStatusCountSerializer},
        tags=["GUIN prisoners Dashboard"],
    )
    def get(self, request):
        objects = Prisoner._default_manager.filter(active_prisoner=True)
        prisoner_filter = self.filterset_class(
            data=request.query_params,
            queryset=objects,
            request=request,
        )
        objects = prisoner_filter.qs
        language_code = normalize_language_code(request.query_params.get("lang"))
        items = get_status_breakdown(objects, language_code=language_code)

        data = {
            "count": objects.count(),
            "items": items,
        }
        return Response(data, status=200)


# Dashboard uchun object type bo'yicha statistikani qaytaruvchi view
class GUINDashboardbyObjectTypeCountView(APIView):
    permission_classes: ClassVar = [IsAuthenticated, IsGuinOrSuperAdmin]
    # permission_classes: ClassVar = []
    filter_backends: ClassVar = [DjangoFilterBackend]
    filterset_class = PrisonerFilter

    @swagger_auto_schema(
        operation_summary="Dashboard object type count",
        operation_description=(
            "Mahkumlar sonini obyekt turi bo'yicha guruhlab qaytaradi. "
            "Har bir obyekt turi uchun erkaklar, ayollar va jami son alohida ko'rsatiladi. "
            "Obyekt turi nomi aktiv API tiliga mos qaytadi."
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
            openapi.Parameter("gender", openapi.IN_QUERY, type=openapi.TYPE_STRING),
            openapi.Parameter("danger_level", openapi.IN_QUERY, type=openapi.TYPE_STRING),
            openapi.Parameter("smena", openapi.IN_QUERY, type=openapi.TYPE_STRING),
            openapi.Parameter("active_prisoner", openapi.IN_QUERY, type=openapi.TYPE_BOOLEAN),
        ],
        responses={200: DashboardObjectTypeCountSerializer},
        tags=["GUIN prisoners Dashboard"],
    )
    def get(self, request):
        objects = Prisoner._default_manager.filter(active_prisoner=True)
        prisoner_filter = self.filterset_class(
            data=request.query_params,
            queryset=objects,
            request=request,
        )
        objects = prisoner_filter.qs
        language_code = normalize_language_code(request.query_params.get("lang"))
        items = get_object_type_breakdown(objects, language_code=language_code)

        data = {
            "count": objects.count(),
            "items": items,
        }
        return Response(data, status=200)


class GUINDashboardbyDiseaseCountView(APIView):
    permission_classes: ClassVar = [IsAuthenticated, IsGuinOrSuperAdmin]
    # permission_classes: ClassVar = []
    filter_backends: ClassVar = [DjangoFilterBackend]
    filterset_class = PrisonerFilter

    @swagger_auto_schema(
        operation_summary="Dashboard disease count",
        operation_description=(
            "Kasalligi bor mahkumlar sonini kasalliklar kesimida qaytaradi. "
            "Har bir kasallik uchun erkaklar, ayollar va jami son alohida ko'rsatiladi. "
            "Kasallik nomi aktiv API tiliga mos qaytadi."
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
            openapi.Parameter("gender", openapi.IN_QUERY, type=openapi.TYPE_STRING),
            openapi.Parameter("danger_level", openapi.IN_QUERY, type=openapi.TYPE_STRING),
            openapi.Parameter("smena", openapi.IN_QUERY, type=openapi.TYPE_STRING),
            openapi.Parameter("active_prisoner", openapi.IN_QUERY, type=openapi.TYPE_BOOLEAN),
        ],
        responses={200: DashboardDiseaseCountSerializer},
        tags=["GUIN prisoners Dashboard"],
    )
    def get(self, request):
        objects = Prisoner._default_manager.filter(active_prisoner=True)
        prisoner_filter = self.filterset_class(
            data=request.query_params,
            queryset=objects,
            request=request,
        )
        objects = prisoner_filter.qs
        language_code = normalize_language_code(request.query_params.get("lang"))
        items = get_disease_breakdown(objects, language_code=language_code)

        data = {
            "count": objects.distinct().count(),
            "items": items,
        }
        return Response(data, status=200)


class GUINDashboardbyDisabilityCountView(APIView):
    permission_classes: ClassVar = [IsAuthenticated, IsGuinOrSuperAdmin]
    # permission_classes: ClassVar = []
    filter_backends: ClassVar = [DjangoFilterBackend]
    filterset_class = PrisonerFilter

    @swagger_auto_schema(
        operation_summary="Dashboard disability count",
        operation_description=(
            "Nogironligi bor mahkumlar sonini nogironlik turlari kesimida qaytaradi. "
            "Har bir nogironlik turi uchun erkaklar, ayollar va jami son alohida ko'rsatiladi. "
            "Nogironlik turi nomi aktiv API tiliga mos qaytadi."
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
            openapi.Parameter("gender", openapi.IN_QUERY, type=openapi.TYPE_STRING),
            openapi.Parameter("danger_level", openapi.IN_QUERY, type=openapi.TYPE_STRING),
            openapi.Parameter("smena", openapi.IN_QUERY, type=openapi.TYPE_STRING),
            openapi.Parameter("active_prisoner", openapi.IN_QUERY, type=openapi.TYPE_BOOLEAN),
        ],
        responses={200: DashboardDisabilityCountSerializer},
        tags=["GUIN prisoners Dashboard"],
    )
    def get(self, request):
        objects = Prisoner._default_manager.filter(active_prisoner=True)
        prisoner_filter = self.filterset_class(
            data=request.query_params,
            queryset=objects,
            request=request,
        )
        objects = prisoner_filter.qs
        language_code = normalize_language_code(request.query_params.get("lang"))
        items = get_disability_breakdown(objects, language_code=language_code)

        data = {
            "count": objects.count(),
            "items": items,
        }
        return Response(data, status=200)
