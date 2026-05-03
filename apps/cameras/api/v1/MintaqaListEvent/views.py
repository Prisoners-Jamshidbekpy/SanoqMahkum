from typing import ClassVar

from drf_yasg.utils import swagger_auto_schema
from rest_framework.permissions import IsAuthenticated

from apps.employes.permissions import IsMintaqaDashboardUser

from ..event_list_base import MINTAQA_EVENT_LIST_PARAMETERS, BaseHumanDetectionEventListAPIView


class MintaqaHumanDetectionEventListAPIView(BaseHumanDetectionEventListAPIView):
    permission_classes: ClassVar = [IsAuthenticated, IsMintaqaDashboardUser]

    @swagger_auto_schema(
        operation_summary="Mintaqa: detection eventlar ro‘yxati",
        operation_description="Faqat foydalanuvchi mintaqasiga tegishli kamera eventlari.",
        manual_parameters=MINTAQA_EVENT_LIST_PARAMETERS,
        tags=["Mintaqa Cameras"],
    )
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)


MintaqaHumanDetectionEventListView = MintaqaHumanDetectionEventListAPIView
