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
from apps.common.api.v1.GuinDashboard.serializers import (
    ColonyDetailSerializer,
    CommonReferenceSerializer,
    ObjectDetailSerializer,
    ObjectTypeDetailSerializer,
    ProvinceDetailSerializer,
    RegionDetailSerializer,
)
from apps.common.api.v1.GuinDashboard.services import (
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
from apps.employes.permissions import IsMintaqaAdminOrObjectUser, IsMintaqaDashboardUser

_LANG_CREATED_AT = [
    openapi.Parameter("lang", openapi.IN_QUERY, type=openapi.TYPE_STRING),
    *CREATED_AT_RANGE_OPENAPI_PARAMETERS,
]


class MintaqaCommonDashboardBaseAPIView(generics.GenericAPIView):
    permission_classes: ClassVar = [IsAuthenticated, IsMintaqaDashboardUser]

    def get_language_code(self) -> str:
        requested = self.request.query_params.get("lang") or self.request.LANGUAGE_CODE
        return normalize_language_code(requested)

    def get_region_queryset(self):
        return get_region_queryset().filter(pk=self.request.user.region_id)

    def get_province_queryset(self):
        return get_province_queryset().filter(region_id=self.request.user.region_id)

    def get_colony_queryset(self):
        return get_colony_queryset().filter(province__region_id=self.request.user.region_id)

    def get_object_queryset(self):
        return get_object_queryset().filter(colony__province__region_id=self.request.user.region_id)

    def get_object_type_queryset(self):
        return (
            get_object_type_queryset()
            .filter(objects__colony__province__region_id=self.request.user.region_id)
            .distinct()
        )


class MintaqaRegionAPIView(MintaqaCommonDashboardBaseAPIView, generics.RetrieveAPIView):
    serializer_class = RegionDetailSerializer

    @swagger_auto_schema(
        operation_summary="Current region detail",
        manual_parameters=[openapi.Parameter("lang", openapi.IN_QUERY, type=openapi.TYPE_STRING)],
        responses={200: RegionDetailSerializer},
        tags=["Mintaqa Common Dashboard"],
    )
    def get(self, request, *args, **kwargs):
        region = self.get_region_queryset().get()
        serializer = self.get_serializer(
            build_region_detail(region, language_code=self.get_language_code())
        )
        return Response(serializer.data)


class MintaqaProvinceListAPIView(MintaqaCommonDashboardBaseAPIView, generics.ListAPIView):
    serializer_class = CommonReferenceSerializer

    @swagger_auto_schema(
        operation_summary="Current region provinces",
        manual_parameters=_LANG_CREATED_AT,
        responses={200: CommonReferenceSerializer(many=True)},
        tags=["Mintaqa Common Dashboard"],
    )
    def get(self, request, *args, **kwargs):
        language_code = self.get_language_code()
        return Response(
            [
                serialize_reference(province, language_code=language_code)
                for province in apply_created_at_from_mapping(
                    self.get_province_queryset(), request.query_params
                )
            ]
        )


class MintaqaProvinceRetrieveAPIView(MintaqaCommonDashboardBaseAPIView, generics.RetrieveAPIView):
    serializer_class = ProvinceDetailSerializer

    def get_queryset(self):
        return self.get_province_queryset()

    @swagger_auto_schema(
        operation_summary="Current region province detail",
        manual_parameters=[openapi.Parameter("lang", openapi.IN_QUERY, type=openapi.TYPE_STRING)],
        responses={200: ProvinceDetailSerializer},
        tags=["Mintaqa Common Dashboard"],
    )
    def get(self, request, *args, **kwargs):
        province = self.get_object()
        serializer = self.get_serializer(
            build_province_detail(province, language_code=self.get_language_code())
        )
        return Response(serializer.data)


class MintaqaColonyListAPIView(MintaqaCommonDashboardBaseAPIView, generics.ListAPIView):
    serializer_class = CommonReferenceSerializer

    @swagger_auto_schema(
        operation_summary="Current region colonies",
        manual_parameters=_LANG_CREATED_AT,
        responses={200: CommonReferenceSerializer(many=True)},
        tags=["Mintaqa Common Dashboard"],
    )
    def get(self, request, *args, **kwargs):
        language_code = self.get_language_code()
        return Response(
            [
                serialize_reference(colony, language_code=language_code)
                for colony in apply_created_at_from_mapping(
                    self.get_colony_queryset(), request.query_params
                )
            ]
        )


class MintaqaColonyRetrieveAPIView(MintaqaCommonDashboardBaseAPIView, generics.RetrieveAPIView):
    serializer_class = ColonyDetailSerializer

    def get_queryset(self):
        return self.get_colony_queryset()

    @swagger_auto_schema(
        operation_summary="Current region colony detail",
        manual_parameters=[openapi.Parameter("lang", openapi.IN_QUERY, type=openapi.TYPE_STRING)],
        responses={200: ColonyDetailSerializer},
        tags=["Mintaqa Common Dashboard"],
    )
    def get(self, request, *args, **kwargs):
        colony = self.get_object()
        serializer = self.get_serializer(
            build_colony_detail(colony, language_code=self.get_language_code())
        )
        return Response(serializer.data)


class MintaqaObjectTypeListAPIView(MintaqaCommonDashboardBaseAPIView, generics.ListAPIView):
    serializer_class = CommonReferenceSerializer

    @swagger_auto_schema(
        operation_summary="Current region object types",
        manual_parameters=_LANG_CREATED_AT,
        responses={200: CommonReferenceSerializer(many=True)},
        tags=["Mintaqa Common Dashboard"],
    )
    def get(self, request, *args, **kwargs):
        language_code = self.get_language_code()
        return Response(
            [
                serialize_reference(object_type, language_code=language_code)
                for object_type in apply_created_at_from_mapping(
                    self.get_object_type_queryset(), request.query_params
                )
            ]
        )


class MintaqaObjectTypeRetrieveAPIView(
    MintaqaCommonDashboardBaseAPIView,
    generics.RetrieveAPIView,
):
    serializer_class = ObjectTypeDetailSerializer

    def get_queryset(self):
        return self.get_object_type_queryset()

    @swagger_auto_schema(
        operation_summary="Current region object type detail",
        manual_parameters=_LANG_CREATED_AT,
        responses={200: ObjectTypeDetailSerializer},
        tags=["Mintaqa Common Dashboard"],
    )
    def get(self, request, *args, **kwargs):
        object_type = self.get_object()
        serializer = self.get_serializer(
            {
                **build_object_type_detail(object_type, language_code=self.get_language_code()),
                "objects": [
                    serialize_reference(obj, language_code=self.get_language_code())
                    for obj in apply_created_at_from_mapping(
                        self.get_object_queryset().filter(object_type_id=object_type.id),
                        request.query_params,
                    )
                ],
            }
        )
        return Response(serializer.data)


class MintaqaObjectListAPIView(MintaqaCommonDashboardBaseAPIView, generics.ListAPIView):
    permission_classes: ClassVar = [IsAuthenticated, IsMintaqaAdminOrObjectUser]
    serializer_class = CommonReferenceSerializer

    @swagger_auto_schema(
        operation_summary="Current region objects",
        manual_parameters=_LANG_CREATED_AT,
        responses={200: CommonReferenceSerializer(many=True)},
        tags=["Mintaqa Common Dashboard"],
    )
    def get(self, request, *args, **kwargs):
        language_code = self.get_language_code()
        return Response(
            [
                serialize_reference(obj, language_code=language_code)
                for obj in apply_created_at_from_mapping(
                    self.get_object_queryset(), request.query_params
                )
            ]
        )


class MintaqaObjectRetrieveAPIView(MintaqaCommonDashboardBaseAPIView, generics.RetrieveAPIView):
    serializer_class = ObjectDetailSerializer

    def get_queryset(self):
        return self.get_object_queryset()

    @swagger_auto_schema(
        operation_summary="Current region object detail",
        manual_parameters=[openapi.Parameter("lang", openapi.IN_QUERY, type=openapi.TYPE_STRING)],
        responses={200: ObjectDetailSerializer},
        tags=["Mintaqa Common Dashboard"],
    )
    def get(self, request, *args, **kwargs):
        obj = self.get_object()
        serializer = self.get_serializer(
            build_object_detail(obj, language_code=self.get_language_code())
        )
        return Response(serializer.data)
