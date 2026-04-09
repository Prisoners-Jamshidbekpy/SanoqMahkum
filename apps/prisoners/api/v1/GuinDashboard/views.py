from typing import ClassVar

from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.prisoners.filters.prisoner_filters import PrisonerFilter
from apps.prisoners.models import Prisoner

# from .serializers import DashboardGenderSerializer


# Dashboard uchun gender bo'yicha statistikani qaytaruvchi view
class GUINDashboardGenderView(APIView):
    # permission_classes: ClassVar = [IsAuthenticated, IsGuinOrSuperAdmin]
    permission_classes: ClassVar = []
    filter_backends: ClassVar = [DjangoFilterBackend]
    filterset_class = PrisonerFilter

    def get(self, request):
        objects = Prisoner._default_manager.filter(active_prisoner=True)
        prisoner_filter = self.filterset_class(
            data=request.query_params,
            queryset=objects,
            request=request,
        )
        objects = prisoner_filter.qs

        male_count = objects.filter(gender="MALE").count()
        female_count = objects.filter(gender="FEMALE").count()
        total_count = objects.count()
        male_prosentage = (male_count / total_count) * 100 if total_count else 0
        female_prosentage = (female_count / total_count) * 100 if total_count else 0

        data = {
            "male_count": male_count,
            "female_count": female_count,
            "male_prosentage": male_prosentage,
            "female_prosentage": female_prosentage,
            "total_count": total_count,
        }
        return Response(data, status=200)
