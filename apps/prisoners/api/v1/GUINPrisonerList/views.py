from typing import ClassVar

from drf_yasg.utils import swagger_auto_schema
from rest_framework.permissions import IsAuthenticated

from apps.employes.permissions import IsGuinOrSuperAdmin
from apps.prisoners.api.v1.GUINDash.services import get_prisoner_list_queryset
from apps.prisoners.api.v1.prisoner_list_base import (
    GUIN_LIST_PARAMETERS,
    PRISONER_LIST_SWAGGER_PRODUCES,
    PRISONER_LIST_SWAGGER_RESPONSES,
    BasePrisonerListAPIView,
)


class GUINPrisonerListAPIView(BasePrisonerListAPIView):
    permission_classes: ClassVar = [IsAuthenticated, IsGuinOrSuperAdmin]

    def get_base_queryset(self):
        return get_prisoner_list_queryset()

    @swagger_auto_schema(
        operation_summary="GUIN prisoner list",
        operation_description=(
            "GUIN yoki superadmin uchun faol mahkumlar ro'yxatini qaytaradi. "
            "Tilni URL prefiksi yoki `?lang=` orqali boshqarish mumkin."
        ),
        manual_parameters=GUIN_LIST_PARAMETERS,
        produces=PRISONER_LIST_SWAGGER_PRODUCES,
        responses=PRISONER_LIST_SWAGGER_RESPONSES,
        tags=["GUIN prisoners"],
    )
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)


GUINPrisonerListView = GUINPrisonerListAPIView

__all__ = ["GUINPrisonerListAPIView", "GUINPrisonerListView"]
