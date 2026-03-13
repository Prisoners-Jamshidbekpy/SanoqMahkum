from django.db import models


class GUIN(models.TextChoices):
    """GUI types."""

    GUIN = "GUIN", "GUIN"  # first value for writing to db, second value for display in admin panel


class Gender(models.TextChoices):
    """Gender types."""

    MALE = "MALE", "MALE"
    FEMALE = "FEMALE", "FEMALE"
