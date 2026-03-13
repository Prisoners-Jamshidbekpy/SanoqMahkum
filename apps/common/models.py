from django.db import models
from apps.base.models import BaseModel
from apps.base.choices import GUIN


class Region(BaseModel):
    """Region model."""
    name = models.CharField(max_length=255, verbose_name="Mintaqa nomi")
    addition_info = models.TextField(verbose_name="Qo'shimcha ma'lumot", blank=True, null=True)

    # GUIN type for Jamshodbek
    guin = models.CharField(max_length=20, choices=GUIN.choices, default=GUIN.GUIN, verbose_name="GUIN turi")

    # Unique ID for the region, for example, a 1-digit number. It need for classification.
    unique_id = models.IntegerField(verbose_name="Unikal ID", unique=True, null=True, blank=True)

    class Meta:
        verbose_name = "Mintaqa"
        verbose_name_plural = "Mintaqalar"

    def __str__(self):
        return self.name


class Province(BaseModel):
    """Province model."""
    name = models.CharField(max_length=255, verbose_name="Viloyat nomi")
    addition_info = models.TextField(verbose_name="Qo'shimcha ma'lumot", blank=True, null=True)

    # Unique ID for the province, for example, a 2-digit number. It need for classification.
    unique_id = models.IntegerField(verbose_name="Unikal ID", unique=True, null=True, blank=True)

    # Foreign key to Region for the location of the province
    region = models.ForeignKey(
        Region,
        on_delete=models.CASCADE,
        related_name="provinces",
        verbose_name="Mintaqa"
    )

    class Meta:
        verbose_name = "Viloyat"
        verbose_name_plural = "Viloyatlar"

    def __str__(self):
        return self.name


class Colony(BaseModel):
    """Colony model."""
    name = models.CharField(max_length=255, verbose_name="Manzil koloniya nomi")
    addition_info = models.TextField(verbose_name="Qo'shimcha ma'lumot", blank=True, null=True)

    # Unique ID for the colony, for example, a 3-digit number. It need for classification.
    unique_id = models.IntegerField(verbose_name="Unikal ID", unique=True, null=True, blank=True)
    
    # Foreign key to Province for the location of the colony
    province = models.ForeignKey(
        Province,
        on_delete=models.CASCADE,
        related_name="colonies",
        verbose_name="Viloyat"
    )

    class Meta:
        verbose_name = "Manzil koloniya"
        verbose_name_plural = "Manzil koloniyalar"

    def __str__(self):
        return self.name

class Object_Type(BaseModel):
    """Object type model."""
    name = models.CharField(max_length=255, verbose_name="Shartnoma obyekti turi nomi")
    addition_info = models.TextField(verbose_name="Qo'shimcha ma'lumot", blank=True, null=True)
    # many to many with PStatus
    # pass
    # Belgi
    class Meta:
        verbose_name = "Shartnoma obyekt turi"
        verbose_name_plural = "Shartnoma obyekt turlari"

    def __str__(self):
        return self.name
    
    def objects_count(self):
        return self.objects.count()

class Object(BaseModel):
    """Object model."""
    name = models.CharField(max_length=255, verbose_name="Shartnoma obyekti nomi")
    addition_info = models.TextField(verbose_name="Qo'shimcha ma'lumot", blank=True, null=True)
    unique_id = models.IntegerField(verbose_name="Unikal ID", unique=True, null=True, blank=True)
    
    # Capacity of the object, for example, the number of prisoners it can hold
    capacity = models.IntegerField(verbose_name="Sig'im")

    # Foreign key to Colony for the location of the object
    colony = models.ForeignKey(
        Colony,
        on_delete=models.CASCADE,
        related_name="objects",
        verbose_name="Manzil koloniya"
    )

    # Foreign key to Object_Type to specify the type of the object
    object_type = models.ForeignKey(
        Object_Type,
        on_delete=models.CASCADE,
        related_name="objects",
        verbose_name="Obyekt turi"
    )

    class Meta:
        verbose_name = "Shartnoma obyekt"
        verbose_name_plural = "Shartnoma obyektlari"

    def __str__(self):
        return self.name




