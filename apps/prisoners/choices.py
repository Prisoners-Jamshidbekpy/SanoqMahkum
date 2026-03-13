from django.db import models


class DangerLevel(models.TextChoices):
    """Danger levels."""

    LOW = "PAST", "Past"
    MEDIUM = "O'RTA", "O'rta"
    HIGH = "YUQORI", "Yuqori"
