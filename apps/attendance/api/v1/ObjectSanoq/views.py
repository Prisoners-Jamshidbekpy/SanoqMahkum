from typing import ClassVar

from rest_framework.permissions import IsAuthenticated

from apps.attendance.api.v1.dashboard_base import (
    AttendanceObjectLevelDashboardBaseAPIView,
    AttendancePrisonerLevelDashboardBaseAPIView,
)
from apps.employes.permissions import IsObjectDashboardUser


class ObjectAttendanceObjectDashboardView(AttendanceObjectLevelDashboardBaseAPIView):
    permission_classes: ClassVar = [IsAuthenticated, IsObjectDashboardUser]


class ObjectAttendancePrisonerDashboardView(AttendancePrisonerLevelDashboardBaseAPIView):
    permission_classes: ClassVar = [IsAuthenticated, IsObjectDashboardUser]
