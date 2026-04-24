from typing import ClassVar

from rest_framework.permissions import IsAuthenticated

from apps.attendance.api.v1.dashboard_base import (
    AttendanceObjectLevelDashboardBaseAPIView,
    AttendancePrisonerLevelDashboardBaseAPIView,
)
from apps.employes.permissions import IsManzilKoloniyaDashboardUser


class ManzilKoloniyaAttendanceObjectDashboardView(AttendanceObjectLevelDashboardBaseAPIView):
    permission_classes: ClassVar = [IsAuthenticated, IsManzilKoloniyaDashboardUser]


class ManzilKoloniyaAttendancePrisonerDashboardView(AttendancePrisonerLevelDashboardBaseAPIView):
    permission_classes: ClassVar = [IsAuthenticated, IsManzilKoloniyaDashboardUser]
