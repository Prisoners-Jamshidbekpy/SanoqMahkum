# django imports
from django.contrib.auth.models import AbstractUser, Group
from django.core.exceptions import ValidationError
from django.db import models
from django.utils.translation import gettext_lazy as _

# external imports
from apps.base.models import BaseUser
from apps.common.models import Colony, Object, Province, Region

# local imports
from .choices import EmployeTitle, Role
from .manager import CustomUserManager


# Employe model that inherits from AbstractUser and BaseUser
class Employe(AbstractUser, BaseUser):
    """Model for employees"""

    username = None
    email = None

    # role field to determine the role of the employee
    role = models.CharField(max_length=20, choices=Role.choices, verbose_name=_("Status"))

    # other fields
    division = models.CharField(max_length=100, verbose_name=_("Bo'linma"))
    position = models.CharField(max_length=100, verbose_name=_("Lavozim"))
    title = models.CharField(max_length=20, choices=EmployeTitle.choices, verbose_name=_("Unvon"))

    # place of work
    region = models.ForeignKey(
        Region, on_delete=models.RESTRICT, null=True, blank=True, verbose_name=_("Mintaqa")
    )
    province = models.ForeignKey(
        Province,
        on_delete=models.RESTRICT,
        null=True,
        blank=True,
        verbose_name=_("Viloyat"),
    )
    colony = models.ForeignKey(
        Colony,
        on_delete=models.RESTRICT,
        null=True,
        blank=True,
        verbose_name=_("Manzil koloniya"),
    )
    object = models.ForeignKey(
        Object,
        on_delete=models.RESTRICT,
        null=True,
        blank=True,
        verbose_name=_("Shartnoma obyekti"),
    )

    # integration=true
    extra_data = models.JSONField(null=True, blank=True, verbose_name=_("OneId ma'lumotlari"))

    objects = CustomUserManager()

    EMAIL_FIELD = None
    USERNAME_FIELD = "phone"
    REQUIRED_FIELDS = ()

    class Meta:
        verbose_name = _("Hodim")
        verbose_name_plural = _("Hodimlar")

    def clean(self):
        super().clean()
        # Ensure that the role is valid
        if self.role not in Role.values:
            raise ValidationError({"role": _("Invalid role selected.")})

        # Ensure that the title is valid
        if self.title not in EmployeTitle.values:
            raise ValidationError({"title": _("Invalid title selected.")})
        if self.province_id and self.region_id and self.province.region_id != self.region_id:
            raise ValidationError({"province": _("Viloyat tanlangan mintaqaga mos emas.")})
        if self.colony_id and self.province_id and self.colony.province_id != self.province_id:
            raise ValidationError({"colony": _("Koloniya tanlangan viloyatga mos emas.")})
        if self.colony_id and self.region_id and self.colony.province.region_id != self.region_id:
            raise ValidationError({"colony": _("Koloniya tanlangan mintaqaga mos emas.")})
        if self.object_id and self.colony_id and self.object.colony_id != self.colony_id:
            raise ValidationError({"object": _("Obyekt tanlangan koloniyaga mos emas.")})
        if (
            self.object_id
            and self.province_id
            and self.object.colony.province_id != self.province_id
        ):
            raise ValidationError({"object": _("Obyekt tanlangan viloyatga mos emas.")})
        if (
            self.object_id
            and self.region_id
            and self.object.colony.province.region_id != self.region_id
        ):
            raise ValidationError({"object": _("Obyekt tanlangan mintaqaga mos emas.")})

    def __str__(self):
        return f"{self.full_name} - {self.role}"


class GroupTranslation(models.Model):
    group = models.OneToOneField(
        Group,
        on_delete=models.CASCADE,
        related_name="translation",
        verbose_name=_("Guruh"),
    )
    name_uz_cyrl = models.CharField(
        max_length=150,
        blank=True,
        verbose_name=_("Nomi [uz-cyrl]"),
    )
    name_ru = models.CharField(
        max_length=150,
        blank=True,
        verbose_name=_("Nomi [ru]"),
    )

    class Meta:
        verbose_name = _("Guruh tarjimasi")
        verbose_name_plural = _("Guruh tarjimalari")

    def __str__(self):
        return self.group.name
