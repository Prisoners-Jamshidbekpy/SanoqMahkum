from typing import ClassVar

from rest_framework.permissions import IsAuthenticated

from apps.attendance.api.v1.dashboard_base import (
    AttendanceObjectLevelDashboardBaseAPIView,
    AttendancePrisonerLevelDashboardBaseAPIView,
)
from apps.employes.permissions import IsMintaqaDashboardUser


class MintaqaAttendanceObjectDashboardView(AttendanceObjectLevelDashboardBaseAPIView):
    permission_classes: ClassVar = [IsAuthenticated, IsMintaqaDashboardUser]


class MintaqaAttendancePrisonerDashboardView(AttendancePrisonerLevelDashboardBaseAPIView):
    permission_classes: ClassVar = [IsAuthenticated, IsMintaqaDashboardUser]
