from typing import ClassVar

from rest_framework.permissions import IsAuthenticated

from apps.attendance.api.v1.dashboard_base import (
    AttendanceObjectLevelDashboardBaseAPIView,
    AttendancePrisonerLevelDashboardBaseAPIView,
)
from apps.employes.permissions import IsGuinOrSuperAdmin


class GUINAttendanceObjectDashboardView(AttendanceObjectLevelDashboardBaseAPIView):
    permission_classes: ClassVar = [IsAuthenticated, IsGuinOrSuperAdmin]


class GUINAttendancePrisonerDashboardView(AttendancePrisonerLevelDashboardBaseAPIView):
    permission_classes: ClassVar = [IsAuthenticated, IsGuinOrSuperAdmin]
