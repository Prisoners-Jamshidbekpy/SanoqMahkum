from .GuinSanoq.views import (
    GUINAttendanceObjectDashboardView,
    GUINAttendancePrisonerDashboardView,
)
from .ManzilKaloniyaSanoq.views import (
    ManzilKoloniyaAttendanceObjectDashboardView,
    ManzilKoloniyaAttendancePrisonerDashboardView,
)
from .MintaqaSanoq.views import (
    MintaqaAttendanceObjectDashboardView,
    MintaqaAttendancePrisonerDashboardView,
)
from .ObjectSanoq.views import (
    ObjectAttendanceObjectDashboardView,
    ObjectAttendancePrisonerDashboardView,
)
from .webhook import FaceIDEventWebhookAPIView

__all__ = [
    "FaceIDEventWebhookAPIView",
    "GUINAttendanceObjectDashboardView",
    "GUINAttendancePrisonerDashboardView",
    "ManzilKoloniyaAttendanceObjectDashboardView",
    "ManzilKoloniyaAttendancePrisonerDashboardView",
    "MintaqaAttendanceObjectDashboardView",
    "MintaqaAttendancePrisonerDashboardView",
    "ObjectAttendanceObjectDashboardView",
    "ObjectAttendancePrisonerDashboardView",
]
