# django imports
from django.contrib.auth.models import AbstractUser
from django.db import models
from django.forms import ValidationError

# external imports
from apps.base.models import BaseUser

# local imports
from .choices import EmployeTitle, Role
from .manager import CustomUserManager


# Employe model that inherits from AbstractUser and BaseUser
class Employe(AbstractUser, BaseUser):
    """Model for employees"""

    username = None
    email = None

    # role field to determine the role of the employee
    role = models.CharField(max_length=20, choices=Role.choices, verbose_name="Status")

    # other fields
    division = models.CharField(max_length=100, verbose_name="Bo'linma")
    position = models.CharField(max_length=100, verbose_name="Lavozim")
    title = models.CharField(max_length=20, choices=EmployeTitle.choices, verbose_name="Unvon")

    # integration=true
    extra_data = models.JSONField(null=True, blank=True, verbose_name="OneId ma'lumotlari")

    objects = CustomUserManager()

    EMAIL_FIELD = None
    USERNAME_FIELD = "phone"
    REQUIRED_FIELDS = ()

    class Meta:
        verbose_name = "Hodim"
        verbose_name_plural = "Hodimlar"

    def clean(self):
        # Ensure that the role is valid
        if self.role not in Role.values:
            raise ValidationError({"role": "Invalid role selected."})

        # Ensure that the title is valid
        if self.title not in EmployeTitle.values:
            raise ValidationError({"title": "Invalid title selected."})

    # place of work Belgi

    def __str__(self):
        return f"{self.full_name} - {self.role}"
