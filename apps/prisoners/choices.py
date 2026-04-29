from django.db import models
from django.utils.translation import gettext_lazy as _


class DangerLevel(models.TextChoices):
    """Danger levels."""

    LOW = "PAST", _("Past")
    MEDIUM = "O'RTA", _("O'rta")
    HIGH = "YUQORI", _("Yuqori")


class Smena(models.TextChoices):
    """Smena."""

    FIRST = "BIRINCHI", _("Birinchi (8:00-16:00)")
    SECOND = "IKKINCHI", _("Ikkinchi (16:00-24:00)")
    THIRD = "UCHINCHI", _("Uchinchi (24:00-8:00)")
