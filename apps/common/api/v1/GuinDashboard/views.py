from typing import ClassVar

from drf_yasg import openapi
from drf_yasg.utils import swagger_auto_schema
from rest_framework import generics
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.common.api.created_at_params import (
    CREATED_AT_RANGE_OPENAPI_PARAMETERS,
    apply_created_at_from_mapping,
)
from apps.common.models import Colony, Object, ObjectType, Province, Region
from apps.employes.permissions import IsGuinOrSuperAdmin

from .serializers import (
    ColonyDetailSerializer,
    CommonReferenceSerializer,
    ObjectDetailSerializer,
    ObjectTypeDetailSerializer,
    ProvinceDetailSerializer,
    RegionDetailSerializer,
)
from .services import (
    build_colony_detail,
    build_object_detail,
    build_object_type_detail,
    build_province_detail,
    build_region_detail,
    get_colony_queryset,
    get_object_queryset,
    get_object_type_queryset,
    get_province_queryset,
    get_region_queryset,
    normalize_language_code,
    serialize_reference,
)

_LANG_CREATED_AT = [
    openapi.Parameter("lang", openapi.IN_QUERY, type=openapi.TYPE_STRING),
    *CREATED_AT_RANGE_OPENAPI_PARAMETERS,
]


class CommonDashboardBaseAPIView(generics.GenericAPIView):
    permission_classes: ClassVar = [IsAuthenticated, IsGuinOrSuperAdmin]

    def get_language_code(self) -> str:
        requested = self.request.query_params.get("lang") or self.request.LANGUAGE_CODE
        return normalize_language_code(requested)


class RegionListAPIView(CommonDashboardBaseAPIView, generics.ListAPIView):
    serializer_class = CommonReferenceSerializer

    @swagger_auto_schema(
        operation_summary="Regions list",
        manual_parameters=_LANG_CREATED_AT,
        responses={200: CommonReferenceSerializer(many=True)},
        tags=["GUIN Common Dashboard"],
    )
    def get(self, request, *args, **kwargs):
        language_code = self.get_language_code()
        data = [
            serialize_reference(region, language_code=language_code)
            for region in apply_created_at_from_mapping(get_region_queryset(), request.query_params)
        ]
        return Response(data)


class RegionRetrieveAPIView(CommonDashboardBaseAPIView, generics.RetrieveAPIView):
    queryset = Region._default_manager.prefetch_related("provinces")
    serializer_class = RegionDetailSerializer

    @swagger_auto_schema(
        operation_summary="Region detail",
        manual_parameters=[
            openapi.Parameter("lang", openapi.IN_QUERY, type=openapi.TYPE_STRING),
        ],
        responses={200: RegionDetailSerializer},
        tags=["GUIN Common Dashboard"],
    )
    def get(self, request, *args, **kwargs):
        region = self.get_object()
        serializer = self.get_serializer(
            build_region_detail(region, language_code=self.get_language_code())
        )
        return Response(serializer.data)


class ProvinceListAPIView(CommonDashboardBaseAPIView, generics.ListAPIView):
    serializer_class = CommonReferenceSerializer

    @swagger_auto_schema(
        operation_summary="Provinces list",
        manual_parameters=_LANG_CREATED_AT,
        responses={200: CommonReferenceSerializer(many=True)},
        tags=["GUIN Common Dashboard"],
    )
    def get(self, request, *args, **kwargs):
        language_code = self.get_language_code()
        data = [
            serialize_reference(province, language_code=language_code)
            for province in apply_created_at_from_mapping(
                get_province_queryset(), request.query_params
            )
        ]
        return Response(data)


class ProvinceRetrieveAPIView(CommonDashboardBaseAPIView, generics.RetrieveAPIView):
    queryset = Province._default_manager.select_related("region").prefetch_related("colonies")
    serializer_class = ProvinceDetailSerializer

    @swagger_auto_schema(
        operation_summary="Province detail",
        manual_parameters=[
            openapi.Parameter("lang", openapi.IN_QUERY, type=openapi.TYPE_STRING),
        ],
        responses={200: ProvinceDetailSerializer},
        tags=["GUIN Common Dashboard"],
    )
    def get(self, request, *args, **kwargs):
        province = self.get_object()
        serializer = self.get_serializer(
            build_province_detail(province, language_code=self.get_language_code())
        )
        return Response(serializer.data)


class ColonyListAPIView(CommonDashboardBaseAPIView, generics.ListAPIView):
    serializer_class = CommonReferenceSerializer

    @swagger_auto_schema(
        operation_summary="Colonies list",
        manual_parameters=_LANG_CREATED_AT,
        responses={200: CommonReferenceSerializer(many=True)},
        tags=["GUIN Common Dashboard"],
    )
    def get(self, request, *args, **kwargs):
        language_code = self.get_language_code()
        data = [
            serialize_reference(colony, language_code=language_code)
            for colony in apply_created_at_from_mapping(get_colony_queryset(), request.query_params)
        ]
        return Response(data)


class ColonyRetrieveAPIView(CommonDashboardBaseAPIView, generics.RetrieveAPIView):
    queryset = Colony._default_manager.select_related(
        "province", "province__region"
    ).prefetch_related("objects__object_type")
    serializer_class = ColonyDetailSerializer

    @swagger_auto_schema(
        operation_summary="Colony detail",
        manual_parameters=[
            openapi.Parameter("lang", openapi.IN_QUERY, type=openapi.TYPE_STRING),
        ],
        responses={200: ColonyDetailSerializer},
        tags=["GUIN Common Dashboard"],
    )
    def get(self, request, *args, **kwargs):
        colony = self.get_object()
        serializer = self.get_serializer(
            build_colony_detail(colony, language_code=self.get_language_code())
        )
        return Response(serializer.data)


class ObjectTypeListAPIView(CommonDashboardBaseAPIView, generics.ListAPIView):
    serializer_class = CommonReferenceSerializer

    @swagger_auto_schema(
        operation_summary="Object types list",
        manual_parameters=_LANG_CREATED_AT,
        responses={200: CommonReferenceSerializer(many=True)},
        tags=["GUIN Common Dashboard"],
    )
    def get(self, request, *args, **kwargs):
        language_code = self.get_language_code()
        data = [
            serialize_reference(object_type, language_code=language_code)
            for object_type in apply_created_at_from_mapping(
                get_object_type_queryset(), request.query_params
            )
        ]
        return Response(data)


class ObjectTypeRetrieveAPIView(CommonDashboardBaseAPIView, generics.RetrieveAPIView):
    queryset = ObjectType._default_manager.prefetch_related(
        "objects__colony",
        "objects__colony__province",
        "objects__colony__province__region",
    )
    serializer_class = ObjectTypeDetailSerializer

    @swagger_auto_schema(
        operation_summary="Object type detail",
        manual_parameters=[
            openapi.Parameter("lang", openapi.IN_QUERY, type=openapi.TYPE_STRING),
        ],
        responses={200: ObjectTypeDetailSerializer},
        tags=["GUIN Common Dashboard"],
    )
    def get(self, request, *args, **kwargs):
        object_type = self.get_object()
        serializer = self.get_serializer(
            build_object_type_detail(object_type, language_code=self.get_language_code())
        )
        return Response(serializer.data)


class ObjectListAPIView(CommonDashboardBaseAPIView, generics.ListAPIView):
    serializer_class = CommonReferenceSerializer

    @swagger_auto_schema(
        operation_summary="Objects list",
        manual_parameters=_LANG_CREATED_AT,
        responses={200: CommonReferenceSerializer(many=True)},
        tags=["GUIN Common Dashboard"],
    )
    def get(self, request, *args, **kwargs):
        language_code = self.get_language_code()
        data = [
            serialize_reference(obj, language_code=language_code)
            for obj in apply_created_at_from_mapping(get_object_queryset(), request.query_params)
        ]
        return Response(data)


class ObjectRetrieveAPIView(CommonDashboardBaseAPIView, generics.RetrieveAPIView):
    queryset = Object._default_manager.select_related(
        "colony",
        "colony__province",
        "colony__province__region",
        "object_type",
    )
    serializer_class = ObjectDetailSerializer

    @swagger_auto_schema(
        operation_summary="Object detail",
        manual_parameters=[
            openapi.Parameter("lang", openapi.IN_QUERY, type=openapi.TYPE_STRING),
        ],
        responses={200: ObjectDetailSerializer},
        tags=["GUIN Common Dashboard"],
    )
    def get(self, request, *args, **kwargs):
        obj = self.get_object()
        serializer = self.get_serializer(
            build_object_detail(obj, language_code=self.get_language_code())
        )
        return Response(serializer.data)


__all__ = [
    "ColonyListAPIView",
    "ColonyRetrieveAPIView",
    "ObjectListAPIView",
    "ObjectRetrieveAPIView",
    "ObjectTypeListAPIView",
    "ObjectTypeRetrieveAPIView",
    "ProvinceListAPIView",
    "ProvinceRetrieveAPIView",
    "RegionListAPIView",
    "RegionRetrieveAPIView",
]
