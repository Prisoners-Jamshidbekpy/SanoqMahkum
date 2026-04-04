from django.db import models
from django.utils.translation import gettext_lazy as _


class DangerLevel(models.TextChoices):
    """Danger levels."""

    LOW = "PAST", _("Past")
    MEDIUM = "O'RTA", _("O'rta")
    HIGH = "YUQORI", _("Yuqori")
