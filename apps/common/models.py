from django.db import models
from django.utils.translation import gettext_lazy as _

from apps.base.choices import GUIN
from apps.base.models import BaseModel


class Region(BaseModel):
    """Region model."""

    name = models.CharField(max_length=255, verbose_name=_("Mintaqa nomi"))
    addition_info = models.TextField(verbose_name=_("Qo'shimcha ma'lumot"), blank=True, null=True)

    # GUIN type for Jamshidbek
    guin = models.CharField(
        max_length=20, choices=GUIN.choices, default=GUIN.GUIN, verbose_name=_("GUIN turi")
    )

    # Unique ID for the region, for example, a 1-digit number. It need for classification.
    unique_id = models.IntegerField(verbose_name=_("Unikal ID"), unique=True, null=True, blank=True)

    class Meta:
        verbose_name = _("Mintaqa")
        verbose_name_plural = _("Mintaqalar")

    def __str__(self):
        return self.name


class Province(BaseModel):
    """Province model."""

    name = models.CharField(max_length=255, verbose_name=_("Viloyat nomi"))
    addition_info = models.TextField(verbose_name=_("Qo'shimcha ma'lumot"), blank=True, null=True)

    # Unique ID for the province, for example, a 4-digit number. It need for classification.
    unique_id = models.IntegerField(verbose_name=_("Unikal ID"), unique=True, null=True, blank=True)

    # Foreign key to Region for the location of the province
    region = models.ForeignKey(
        Region, on_delete=models.RESTRICT, related_name="provinces", verbose_name=_("Mintaqa")
    )

    class Meta:
        verbose_name = _("Viloyat")
        verbose_name_plural = _("Viloyatlar")

    def __str__(self):
        return self.name


class Colony(BaseModel):
    """Colony model."""

    name = models.CharField(max_length=255, verbose_name=_("Manzil koloniya nomi"))
    addition_info = models.TextField(verbose_name=_("Qo'shimcha ma'lumot"), blank=True, null=True)

    # Unique ID for the colony, for example, a 3-digit number. It need for classification.
    unique_id = models.IntegerField(verbose_name=_("Unikal ID"), unique=True, null=True, blank=True)

    # Foreign key to Province for the location of the colony
    province = models.ForeignKey(
        Province, on_delete=models.RESTRICT, related_name="colonies", verbose_name=_("Viloyat")
    )

    class Meta:
        verbose_name = _("Manzil koloniya")
        verbose_name_plural = _("Manzil koloniyalar")

    def __str__(self):
        return self.name


class ObjectType(BaseModel):
    """Object type model."""

    name = models.CharField(max_length=255, verbose_name=_("Shartnoma obyekti turi nomi"))
    addition_info = models.TextField(verbose_name=_("Qo'shimcha ma'lumot"), blank=True, null=True)

    class Meta:
        verbose_name = _("Shartnoma obyekt turi")
        verbose_name_plural = _("Shartnoma obyekt turlari")

    def __str__(self):
        return self.name

    def objects_count(self):
        return self.objects.count()

    objects_count.short_description = _("Obyektlar soni")


class Object(BaseModel):
    """Object model."""

    name = models.CharField(max_length=255, verbose_name=_("Shartnoma obyekti nomi"))
    addition_info = models.TextField(verbose_name=_("Qo'shimcha ma'lumot"), blank=True, null=True)
    unique_id = models.IntegerField(verbose_name=_("Unikal ID"), unique=True, null=True, blank=True)

    # Capacity of the object, for example, the number of prisoners it can hold
    capacity = models.IntegerField(verbose_name=_("Sig'im"))

    # Foreign key to Colony for the location of the object
    colony = models.ForeignKey(
        Colony, on_delete=models.RESTRICT, related_name="objects", verbose_name=_("Manzil koloniya")
    )

    # Foreign key to Object_Type to specify the type of the object
    object_type = models.ForeignKey(
        ObjectType, on_delete=models.RESTRICT, related_name="objects", verbose_name=_("Obyekt turi")
    )

    class Meta:
        verbose_name = _("Shartnoma obyekt")
        verbose_name_plural = _("Shartnoma obyektlari")

    def __str__(self):
        return self.name
