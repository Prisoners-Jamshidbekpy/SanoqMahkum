from typing import ClassVar

from drf_yasg.utils import swagger_auto_schema
from rest_framework.permissions import IsAuthenticated

from apps.employes.permissions import IsObjectDashboardUser
from apps.prisoners.api.v1.GUINDash.services import get_prisoner_list_queryset
from apps.prisoners.api.v1.prisoner_list_base import (
    OBJECT_LIST_PARAMETERS,
    PRISONER_LIST_SWAGGER_PRODUCES,
    PRISONER_LIST_SWAGGER_RESPONSES,
    BasePrisonerListAPIView,
)


class ObjectPrisonerListAPIView(BasePrisonerListAPIView):
    permission_classes: ClassVar = [IsAuthenticated, IsObjectDashboardUser]

    def get_base_queryset(self):
        return get_prisoner_list_queryset().filter(place_object_id=self.request.user.object_id)

    @swagger_auto_schema(
        operation_summary="Object prisoner list",
        operation_description="Foydalanuvchining o'z object scope'i bo'yicha mahkumlar ro'yxati.",
        manual_parameters=OBJECT_LIST_PARAMETERS,
        produces=PRISONER_LIST_SWAGGER_PRODUCES,
        responses=PRISONER_LIST_SWAGGER_RESPONSES,
        tags=["Object prisoners"],
    )
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)


ObjectPrisonerListView = ObjectPrisonerListAPIView

__all__ = ["ObjectPrisonerListAPIView", "ObjectPrisonerListView"]
