from django.db import models
from django.utils.translation import gettext_lazy as _


class GUIN(models.TextChoices):
    """GUI types."""

    GUIN = "GUIN", _("GUIN")


class Gender(models.TextChoices):
    """Gender types."""

    MALE = "MALE", _("Erkak")
    FEMALE = "FEMALE", _("Ayol")
