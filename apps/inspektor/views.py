from typing import ClassVar

from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import generics, status
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken, TokenError

from apps.attendance.dashboard_services import (
    get_object_level_dashboard,
    get_prisoner_level_dashboard,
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
from apps.prisoners.api.v1.GUINDash.services import get_prisoner_list_queryset
from apps.prisoners.api.v1.GuinDashboard.services import (
    get_disability_breakdown,
    get_disease_breakdown,
    get_object_type_breakdown,
    get_status_breakdown,
)
from apps.prisoners.api.v1.prisoner_list_base import BasePrisonerListAPIView
from apps.prisoners.filters.prisoner_filters import PrisonerFilter
from apps.prisoners.models import Prisoner

from .serializers import (
    InspectorLoginSerializer,
    InspectorLogoutSerializer,
    InspectorObjectSelectionSerializer,
    InspectorRoleSelectionSerializer,
)
from .services import (
    build_scoped_user,
    build_session_payload,
    clear_session_scope,
    get_accessible_objects,
    get_active_scope,
    get_or_create_inspector_session,
    set_selected_object,
    set_selected_role,
)


class InspectorSessionRequiredMixin:
    permission_classes: ClassVar = [IsAuthenticated]

    def get_language_code(self) -> str:
        requested = self.request.query_params.get("lang") or self.request.LANGUAGE_CODE
        return normalize_language_code(requested)

    def get_scope(self):
        return get_active_scope(self.request.user)

    def get_scoped_user(self):
        return build_scoped_user(self.request.user, self.get_scope())


class InspectorLoginAPIView(generics.GenericAPIView):
    permission_classes: ClassVar = []
    serializer_class = InspectorLoginSerializer

    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.validated_data["user"]
        refresh = RefreshToken.for_user(user)
        payload = build_session_payload(user, language_code=request.query_params.get("lang"))
        return Response(
            {
                "refresh": str(refresh),
                "access": str(refresh.access_token),
                "session": payload,
            },
            status=status.HTTP_200_OK,
        )


class InspectorRoleSelectionAPIView(InspectorSessionRequiredMixin, generics.GenericAPIView):
    serializer_class = InspectorRoleSelectionSerializer

    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        session = get_or_create_inspector_session(request.user)
        set_selected_role(
            session=session,
            selected_role=serializer.validated_data["selected_role"],
        )
        return Response(
            build_session_payload(request.user, language_code=request.query_params.get("lang")),
            status=status.HTTP_200_OK,
        )


class InspectorObjectSelectionAPIView(InspectorSessionRequiredMixin, generics.GenericAPIView):
    serializer_class = InspectorObjectSelectionSerializer

    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        session = get_or_create_inspector_session(request.user)
        set_selected_object(
            session=session,
            selected_object_id=serializer.validated_data["selected_object_id"],
        )
        return Response(
            build_session_payload(request.user, language_code=request.query_params.get("lang")),
            status=status.HTTP_200_OK,
        )


class InspectorProfileAPIView(InspectorSessionRequiredMixin, APIView):
    def get(self, request, *args, **kwargs):
        return Response(
            build_session_payload(request.user, language_code=request.query_params.get("lang")),
            status=status.HTTP_200_OK,
        )


class InspectorLogoutAPIView(InspectorSessionRequiredMixin, generics.GenericAPIView):
    serializer_class = InspectorLogoutSerializer

    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        if refresh_token := serializer.validated_data.get("refresh"):
            try:
                RefreshToken(refresh_token).blacklist()
            except TokenError as exc:
                raise ValidationError({"refresh": str(exc)}) from exc

        clear_session_scope(get_or_create_inspector_session(request.user))
        return Response({"detail": "Sessiya yopildi."}, status=status.HTTP_200_OK)


class InspectorAvailableObjectListAPIView(InspectorSessionRequiredMixin, APIView):
    def get(self, request, *args, **kwargs):
        language_code = self.get_language_code()
        return Response(
            [
                serialize_reference(obj, language_code=language_code)
                for obj in get_accessible_objects(request.user)
            ],
            status=status.HTTP_200_OK,
        )


class InspectorCommonDashboardBaseAPIView(InspectorSessionRequiredMixin, generics.GenericAPIView):
    def get_colony(self):
        return self.get_scope().colony

    def get_object_queryset(self):
        scope = self.get_scope()
        queryset = get_object_queryset()
        if scope.selected_object is not None:
            return queryset.filter(pk=scope.selected_object.id)
        if scope.colony is None:
            return queryset.none()
        return queryset.filter(colony_id=scope.colony.id)

    def get_object_type_queryset(self):
        scope = self.get_scope()
        queryset = get_object_type_queryset()
        if scope.selected_object is not None:
            return queryset.filter(objects__id=scope.selected_object.id).distinct()
        if scope.colony is None:
            return queryset.none()
        return queryset.filter(objects__colony_id=scope.colony.id).distinct()


class InspectorColonyAPIView(InspectorCommonDashboardBaseAPIView, generics.RetrieveAPIView):
    serializer_class = ColonyDetailSerializer

    def get(self, request, *args, **kwargs):
        colony = self.get_colony()
        serializer = self.get_serializer(
            {
                **build_colony_detail(colony, language_code=self.get_language_code()),
                "objects": [
                    serialize_reference(obj, language_code=self.get_language_code())
                    for obj in self.get_object_queryset()
                ],
            }
        )
        return Response(serializer.data)


class InspectorObjectTypeListAPIView(InspectorCommonDashboardBaseAPIView, generics.ListAPIView):
    serializer_class = CommonReferenceSerializer

    def get(self, request, *args, **kwargs):
        language_code = self.get_language_code()
        return Response(
            [
                serialize_reference(object_type, language_code=language_code)
                for object_type in self.get_object_type_queryset()
            ]
        )


class InspectorObjectTypeRetrieveAPIView(
    InspectorCommonDashboardBaseAPIView, generics.RetrieveAPIView
):
    serializer_class = ObjectTypeDetailSerializer

    def get_queryset(self):
        return self.get_object_type_queryset()

    def get(self, request, *args, **kwargs):
        object_type = self.get_object()
        serializer = self.get_serializer(
            {
                **build_object_type_detail(object_type, language_code=self.get_language_code()),
                "objects": [
                    serialize_reference(obj, language_code=self.get_language_code())
                    for obj in self.get_object_queryset().filter(object_type_id=object_type.id)
                ],
            }
        )
        return Response(serializer.data)


class InspectorObjectListAPIView(InspectorCommonDashboardBaseAPIView, generics.ListAPIView):
    serializer_class = CommonReferenceSerializer

    def get(self, request, *args, **kwargs):
        language_code = self.get_language_code()
        return Response(
            [
                serialize_reference(obj, language_code=language_code)
                for obj in self.get_object_queryset()
            ]
        )


class InspectorObjectRetrieveAPIView(InspectorCommonDashboardBaseAPIView, generics.RetrieveAPIView):
    serializer_class = ObjectDetailSerializer

    def get_queryset(self):
        return self.get_object_queryset()

    def get(self, request, *args, **kwargs):
        obj = self.get_object()
        serializer = self.get_serializer(
            build_object_detail(obj, language_code=self.get_language_code())
        )
        return Response(serializer.data)


class InspectorPrisonerListAPIView(InspectorSessionRequiredMixin, BasePrisonerListAPIView):
    def get_base_queryset(self):
        scope = self.get_scope()
        queryset = get_prisoner_list_queryset()
        if scope.selected_object is not None:
            return queryset.filter(place_object_id=scope.selected_object.id)
        if scope.colony is None:
            return queryset.none()
        return queryset.filter(colony_id=scope.colony.id)


class InspectorPrisonerDashboardBaseAPIView(InspectorSessionRequiredMixin, APIView):
    permission_classes: ClassVar = [IsAuthenticated]
    filter_backends: ClassVar = [DjangoFilterBackend]
    filterset_class = PrisonerFilter

    def get_filtered_queryset(self):
        scope = self.get_scope()
        queryset = Prisoner._default_manager.filter(active_prisoner=True)
        if scope.selected_object is not None:
            queryset = queryset.filter(place_object_id=scope.selected_object.id)
        elif scope.colony is not None:
            queryset = queryset.filter(colony_id=scope.colony.id)
        else:
            queryset = queryset.none()
        prisoner_filter = self.filterset_class(
            data=self.request.query_params,
            queryset=queryset,
            request=self.request,
        )
        return prisoner_filter.qs


class InspectorDashboardGenderAPIView(InspectorPrisonerDashboardBaseAPIView):
    def get(self, request, *args, **kwargs):
        queryset = self.get_filtered_queryset()
        male_count = queryset.filter(gender="MALE").count()
        female_count = queryset.filter(gender="FEMALE").count()
        total_count = queryset.count()
        return Response(
            {
                "male_count": male_count,
                "female_count": female_count,
                "male_prosentage": (male_count / total_count) * 100 if total_count else 0,
                "female_prosentage": (female_count / total_count) * 100 if total_count else 0,
                "total_count": total_count,
            },
            status=status.HTTP_200_OK,
        )


class InspectorDashboardStatusAPIView(InspectorPrisonerDashboardBaseAPIView):
    def get(self, request, *args, **kwargs):
        queryset = self.get_filtered_queryset()
        return Response(
            {
                "count": queryset.count(),
                "items": get_status_breakdown(queryset, language_code=self.get_language_code()),
            },
            status=status.HTTP_200_OK,
        )


class InspectorDashboardObjectTypeAPIView(InspectorPrisonerDashboardBaseAPIView):
    def get(self, request, *args, **kwargs):
        queryset = self.get_filtered_queryset()
        return Response(
            {
                "count": queryset.count(),
                "items": get_object_type_breakdown(
                    queryset, language_code=self.get_language_code()
                ),
            },
            status=status.HTTP_200_OK,
        )


class InspectorDashboardDiseaseAPIView(InspectorPrisonerDashboardBaseAPIView):
    def get(self, request, *args, **kwargs):
        queryset = self.get_filtered_queryset()
        return Response(
            {
                "count": queryset.distinct().count(),
                "items": get_disease_breakdown(queryset, language_code=self.get_language_code()),
            },
            status=status.HTTP_200_OK,
        )


class InspectorDashboardDisabilityAPIView(InspectorPrisonerDashboardBaseAPIView):
    def get(self, request, *args, **kwargs):
        queryset = self.get_filtered_queryset()
        return Response(
            {
                "count": queryset.count(),
                "items": get_disability_breakdown(queryset, language_code=self.get_language_code()),
            },
            status=status.HTTP_200_OK,
        )


class InspectorAttendanceObjectDashboardAPIView(InspectorSessionRequiredMixin, APIView):
    permission_classes: ClassVar = [IsAuthenticated]

    def get(self, request, *args, **kwargs):
        return Response(
            get_object_level_dashboard(self.get_scoped_user(), request.query_params),
            status=status.HTTP_200_OK,
        )


class InspectorAttendancePrisonerDashboardAPIView(InspectorSessionRequiredMixin, APIView):
    permission_classes: ClassVar = [IsAuthenticated]

    def get(self, request, *args, **kwargs):
        return Response(
            get_prisoner_level_dashboard(self.get_scoped_user(), request.query_params),
            status=status.HTTP_200_OK,
        )
