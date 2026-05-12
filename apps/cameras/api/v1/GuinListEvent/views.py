from typing import ClassVar

from drf_yasg.utils import swagger_auto_schema
from rest_framework.permissions import IsAuthenticated

from apps.employes.permissions import IsGuinOrSuperAdmin

from ..event_list_base import EVENT_LIST_FILTER_PARAMETERS, BaseHumanDetectionEventListAPIView


class GuinHumanDetectionEventListAPIView(BaseHumanDetectionEventListAPIView):
    permission_classes: ClassVar = [IsAuthenticated, IsGuinOrSuperAdmin]

    @swagger_auto_schema(
        operation_summary="GUIN / Superadmin: barcha detection eventlar ro‘yxati",
        operation_description=(
            "Rol doirasida (butun tizim) `HumanDetectionEvent` yozuvlari. "
            "`event_type`, `is_simulated`, `is_read`, kamera/o‘bekt filtrlari, "
            "`timestamp_*`, `created_at_*`, `search`."
        ),
        manual_parameters=EVENT_LIST_FILTER_PARAMETERS,
        tags=["GUIN Cameras"],
    )
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)


GuinHumanDetectionEventListView = GuinHumanDetectionEventListAPIView
