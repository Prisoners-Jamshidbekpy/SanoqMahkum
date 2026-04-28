from typing import ClassVar

from django.core.exceptions import ValidationError
from django.db import models
from django.utils.translation import gettext_lazy as _

from apps.base.models import BaseModel
from apps.common.models import Object
from apps.employes.choices import Role
from apps.employes.models import Employe


class InspectorSessionRole(models.TextChoices):
    MANZIL_KOLONIYA = Role.MANZIL_KOLONIYA, _("Manzil koloniya")
    INSPEKTOR = Role.INSPEKTOR, _("Inspektor")


class InspectorSession(BaseModel):
    user = models.OneToOneField(
        Employe,
        on_delete=models.CASCADE,
        related_name="inspector_session",
        verbose_name=_("Foydalanuvchi"),
    )
    selected_role = models.CharField(
        max_length=20,
        choices=InspectorSessionRole.choices,
        null=True,
        blank=True,
        verbose_name=_("Tanlangan rol"),
    )
    selected_object = models.ForeignKey(
        Object,
        on_delete=models.RESTRICT,
        related_name="inspector_sessions",
        null=True,
        blank=True,
        verbose_name=_("Tanlangan obyekt"),
    )

    class Meta:
        verbose_name = _("Inspektor sessiyasi")
        verbose_name_plural = _("Inspektor sessiyalari")
        ordering: ClassVar[list[str]] = ["-updated_at", "-id"]

    def clean(self):
        super().clean()
        if self.selected_role != InspectorSessionRole.INSPEKTOR and self.selected_object_id:
            raise ValidationError(
                {"selected_object": _("Obyekt faqat inspektor roli tanlanganda berilishi mumkin.")}
            )
        if (
            self.selected_object_id
            and self.user.colony_id
            and self.selected_object.colony_id != self.user.colony_id
        ):
            raise ValidationError(
                {"selected_object": _("Tanlangan obyekt foydalanuvchi koloniyasiga tegishli emas.")}
            )

    def __str__(self):
        return f"{self.user.full_name} - {self.selected_role or _('Tanlanmagan')}"
