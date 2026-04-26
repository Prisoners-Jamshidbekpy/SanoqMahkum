from django.db import models
from django.utils.translation import gettext_lazy as _


class AttendanceTimeType(models.TextChoices):
    DAY = "day", _("Kun")
    NIGHT = "night", _("Tun")


class AttendanceSessionStatus(models.TextChoices):
    SCHEDULED = "scheduled", _("Rejalashtirilgan")
    ACTIVE = "active", _("Faol")
    FINISHED = "finished", _("Tugallangan")
    CANCELED = "canceled", _("Bekor qilingan")


class AttendanceStatusObject(models.TextChoices):
    ACTIVE = "active", _("Faol")
    FINISHED = "finished", _("Tugallangan")


class AttendanceAssignmentStatus(models.TextChoices):
    ACTIVE = "active", _("Faol")
    FINISHED = "finished", _("Tugallangan")


class FaceIDEventStatus(models.TextChoices):
    RECEIVED = "received", _("Qabul qilindi")
    ACCEPTED = "accepted", _("Qabul qilinib attendancega yozildi")
    IGNORED = "ignored", _("E'tiborga olinmadi")
    DUPLICATE = "duplicate", _("Takroriy event")
    UNMATCHED = "unmatched", _("Mahkum yoki yo'qlama topilmadi")


class AttendanceRecordStatus(models.TextChoices):
    PRESENT = "present", _("Qatnashdi")
    MISSED = "missed", _("Kelmagan")
    SCHEDULED = "scheduled", _("Rejalashtirilgan")
    ACTIVE = "active", _("Faol")
