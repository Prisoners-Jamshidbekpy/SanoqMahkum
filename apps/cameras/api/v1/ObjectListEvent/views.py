from typing import ClassVar

from drf_yasg.utils import swagger_auto_schema
from rest_framework.permissions import IsAuthenticated

from apps.employes.permissions import IsObjectDashboardUser

from ..event_list_base import OBJECT_EVENT_LIST_PARAMETERS, BaseHumanDetectionEventListAPIView


class ObjectHumanDetectionEventListAPIView(BaseHumanDetectionEventListAPIView):
    permission_classes: ClassVar = [IsAuthenticated, IsObjectDashboardUser]

    @swagger_auto_schema(
        operation_summary="Obyekt (inspektor): detection eventlar ro‘yxati",
        operation_description="Faqat biriktirilgan shartnoma obyekti kameralari bo‘yicha eventlar.",
        manual_parameters=OBJECT_EVENT_LIST_PARAMETERS,
        tags=["Object Cameras"],
    )
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)


ObjectHumanDetectionEventListView = ObjectHumanDetectionEventListAPIView
