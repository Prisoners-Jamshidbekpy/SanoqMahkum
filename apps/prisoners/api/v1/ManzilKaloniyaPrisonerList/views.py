from typing import ClassVar

from drf_yasg.utils import swagger_auto_schema
from rest_framework.permissions import IsAuthenticated

from apps.employes.permissions import IsManzilKoloniyaDashboardUser
from apps.prisoners.api.v1.GUINDash.services import get_prisoner_list_queryset
from apps.prisoners.api.v1.prisoner_list_base import (
    MANZIL_KOLONIYA_LIST_PARAMETERS,
    PRISONER_LIST_SWAGGER_PRODUCES,
    PRISONER_LIST_SWAGGER_RESPONSES,
    BasePrisonerListAPIView,
)


class ManzilKaloniyaPrisonerListAPIView(BasePrisonerListAPIView):
    permission_classes: ClassVar = [IsAuthenticated, IsManzilKoloniyaDashboardUser]

    def get_base_queryset(self):
        queryset = get_prisoner_list_queryset().filter(colony_id=self.request.user.colony_id)
        if self.request.user.object_id:
            queryset = queryset.filter(place_object_id=self.request.user.object_id)
        return queryset

    @swagger_auto_schema(
        operation_summary="Manzil koloniya prisoner list",
        operation_description=(
            "Foydalanuvchining o'z manzil koloniya scope'i bo'yicha mahkumlar ro'yxati."
        ),
        manual_parameters=MANZIL_KOLONIYA_LIST_PARAMETERS,
        produces=PRISONER_LIST_SWAGGER_PRODUCES,
        responses=PRISONER_LIST_SWAGGER_RESPONSES,
        tags=["Manzil Koloniya prisoners"],
    )
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)


ManzilKaloniyaPrisonerListView = ManzilKaloniyaPrisonerListAPIView

__all__ = ["ManzilKaloniyaPrisonerListAPIView", "ManzilKaloniyaPrisonerListView"]
