from typing import ClassVar

from drf_yasg.utils import swagger_auto_schema
from rest_framework.permissions import IsAuthenticated

from apps.employes.permissions import IsManzilKoloniyaDashboardUser

from ..event_list_base import (
    MANZIL_KOLONIYA_EVENT_LIST_PARAMETERS,
    BaseHumanDetectionEventListAPIView,
)


class ManzilKoloniyaHumanDetectionEventListAPIView(BaseHumanDetectionEventListAPIView):
    permission_classes: ClassVar = [IsAuthenticated, IsManzilKoloniyaDashboardUser]

    @swagger_auto_schema(
        operation_summary="Manzil koloniya: detection eventlar ro‘yxati",
        operation_description="Koloniya (va agar berilgan bo‘lsa obyekt) doirasidagi eventlar.",
        manual_parameters=MANZIL_KOLONIYA_EVENT_LIST_PARAMETERS,
        tags=["Manzil koloniya Cameras"],
    )
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)


ManzilKoloniyaHumanDetectionEventListView = ManzilKoloniyaHumanDetectionEventListAPIView
