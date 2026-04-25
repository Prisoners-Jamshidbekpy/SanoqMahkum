from typing import ClassVar

from drf_yasg.utils import swagger_auto_schema
from rest_framework.permissions import IsAuthenticated

from apps.employes.permissions import IsMintaqaDashboardUser
from apps.prisoners.api.v1.GUINDash.services import get_prisoner_list_queryset
from apps.prisoners.api.v1.prisoner_list_base import (
    MINTAQA_LIST_PARAMETERS,
    BasePrisonerListAPIView,
)


class MintaqaPrisonerListAPIView(BasePrisonerListAPIView):
    permission_classes: ClassVar = [IsAuthenticated, IsMintaqaDashboardUser]

    def get_base_queryset(self):
        return get_prisoner_list_queryset().filter(region_id=self.request.user.region_id)

    @swagger_auto_schema(
        operation_summary="Mintaqa prisoner list",
        operation_description="Foydalanuvchining o'z mintaqasi bo'yicha mahkumlar ro'yxati.",
        manual_parameters=MINTAQA_LIST_PARAMETERS,
        tags=["Mintaqa prisoners"],
    )
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)


MintaqaPrisonerListView = MintaqaPrisonerListAPIView

__all__ = ["MintaqaPrisonerListAPIView", "MintaqaPrisonerListView"]
