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
)
from apps.common.api.v1.GuinDashboard.services import (
    build_colony_detail,
    build_object_detail,
    build_object_type_detail,
    get_object_queryset,
    get_object_type_queryset,
    normalize_language_code,
    serialize_reference,
)
from apps.employes.permissions import IsManzilKoloniyaDashboardUser

_LANG_CREATED_AT = [
    openapi.Parameter("lang", openapi.IN_QUERY, type=openapi.TYPE_STRING),
    *CREATED_AT_RANGE_OPENAPI_PARAMETERS,
]


class ManzilKoloniyaCommonDashboardBaseAPIView(generics.GenericAPIView):
    permission_classes: ClassVar = [IsAuthenticated, IsManzilKoloniyaDashboardUser]

    def get_language_code(self) -> str:
        requested = self.request.query_params.get("lang") or self.request.LANGUAGE_CODE
        return normalize_language_code(requested)

    def get_colony(self):
        return self.request.user.colony

    def get_object_queryset(self):
        queryset = get_object_queryset().filter(colony_id=self.request.user.colony_id)
        if self.request.user.object_id:
            queryset = queryset.filter(pk=self.request.user.object_id)
        return queryset

    def get_object_type_queryset(self):
        queryset = get_object_type_queryset().filter(objects__colony_id=self.request.user.colony_id)
        if self.request.user.object_id:
            queryset = queryset.filter(objects__id=self.request.user.object_id)
        return queryset.distinct()


class ManzilKoloniyaColonyAPIView(
    ManzilKoloniyaCommonDashboardBaseAPIView,
    generics.RetrieveAPIView,
):
    serializer_class = ColonyDetailSerializer

    @swagger_auto_schema(
        operation_summary="Current colony detail",
        manual_parameters=_LANG_CREATED_AT,
        responses={200: ColonyDetailSerializer},
        tags=["Manzil Koloniya Common Dashboard"],
    )
    def get(self, request, *args, **kwargs):
        colony = self.get_colony()
        serializer = self.get_serializer(
            {
                **build_colony_detail(colony, language_code=self.get_language_code()),
                "objects": [
                    serialize_reference(obj, language_code=self.get_language_code())
                    for obj in apply_created_at_from_mapping(
                        self.get_object_queryset(), request.query_params
                    )
                ],
            }
        )
        return Response(serializer.data)


class ManzilKoloniyaObjectTypeListAPIView(
    ManzilKoloniyaCommonDashboardBaseAPIView,
    generics.ListAPIView,
):
    serializer_class = CommonReferenceSerializer

    @swagger_auto_schema(
        operation_summary="Current colony object types",
        manual_parameters=_LANG_CREATED_AT,
        responses={200: CommonReferenceSerializer(many=True)},
        tags=["Manzil Koloniya Common Dashboard"],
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


class ManzilKoloniyaObjectTypeRetrieveAPIView(
    ManzilKoloniyaCommonDashboardBaseAPIView,
    generics.RetrieveAPIView,
):
    serializer_class = ObjectTypeDetailSerializer

    def get_queryset(self):
        return self.get_object_type_queryset()

    @swagger_auto_schema(
        operation_summary="Current colony object type detail",
        manual_parameters=_LANG_CREATED_AT,
        responses={200: ObjectTypeDetailSerializer},
        tags=["Manzil Koloniya Common Dashboard"],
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


class ManzilKoloniyaObjectListAPIView(
    ManzilKoloniyaCommonDashboardBaseAPIView,
    generics.ListAPIView,
):
    serializer_class = CommonReferenceSerializer

    @swagger_auto_schema(
        operation_summary="Current colony objects",
        manual_parameters=_LANG_CREATED_AT,
        responses={200: CommonReferenceSerializer(many=True)},
        tags=["Manzil Koloniya Common Dashboard"],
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


class ManzilKoloniyaObjectRetrieveAPIView(
    ManzilKoloniyaCommonDashboardBaseAPIView,
    generics.RetrieveAPIView,
):
    serializer_class = ObjectDetailSerializer

    def get_queryset(self):
        return self.get_object_queryset()

    @swagger_auto_schema(
        operation_summary="Current colony object detail",
        manual_parameters=[openapi.Parameter("lang", openapi.IN_QUERY, type=openapi.TYPE_STRING)],
        responses={200: ObjectDetailSerializer},
        tags=["Manzil Koloniya Common Dashboard"],
    )
    def get(self, request, *args, **kwargs):
        obj = self.get_object()
        serializer = self.get_serializer(
            build_object_detail(obj, language_code=self.get_language_code())
        )
        return Response(serializer.data)
