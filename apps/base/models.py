import os

from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from .choices import Gender
from .utils import generate_uuid


def media_upload_to(_instance, filename):
    # Faqat fayl nomi — aks holda upload_to ikki marta qo'shiladi yoki path ichida path bo'ladi
    safe = os.path.basename(filename) or "upload.jpg"
    return timezone.now().strftime("photos/%Y/%m/%d/") + safe


def generate_passport_id() -> str:
    return f"AD-{generate_uuid()}"


class BaseModel(models.Model):
    created_at = models.DateTimeField(auto_now_add=True, verbose_name=_("Yaratilgan vaqti"))
    updated_at = models.DateTimeField(auto_now=True, verbose_name=_("Yangilangan vaqti"))

    class Meta:
        abstract = True


class Dummy(BaseModel):
    name = models.CharField(max_length=255, verbose_name=_("Nomi"))

    def __str__(self):
        return self.name


class BaseUser(BaseModel):
    # Personal information
    first_name = models.CharField(max_length=255, verbose_name=_("Ism"))
    last_name = models.CharField(max_length=255, verbose_name=_("Familiya"))
    father_name = models.CharField(max_length=255, verbose_name=_("Otasining ismi"))
    full_name = models.CharField(max_length=255, verbose_name=_("To'liq ism"))
    gender = models.CharField(max_length=10, choices=Gender.choices, verbose_name=_("Jins"))
    birth_date = models.DateField(null=True, blank=True, verbose_name=_("Tug'ilgan sana"))
    citizenship = models.CharField(
        max_length=255, default="Uzbekistan", verbose_name=_("Fuqarolik")
    )
    pinfl = models.CharField(
        max_length=255, unique=True, default=generate_uuid, verbose_name="PINFL"
    )
    passport_id = models.CharField(
        max_length=255,
        unique=True,
        default=generate_passport_id,
        verbose_name=_("Passport seriya va raqami"),
    )
    birthplace = models.CharField(
        max_length=255, null=True, blank=True, verbose_name=_("Tug'ilgan joyi")
    )
    nationality = models.CharField(max_length=255, null=True, blank=True, verbose_name=_("Millati"))
    photo = models.ImageField(
        upload_to=media_upload_to, null=True, blank=True, verbose_name=_("Rasm")
    )

    # biometric data
    faceid = models.TextField(null=True, blank=True, verbose_name=_("FaceID"))
    fingerprint = models.TextField(null=True, blank=True, verbose_name=_("Barmoq izi"))

    # Address and call information
    permanent_residence = models.CharField(
        max_length=255, null=True, blank=True, verbose_name=_("Doimiy yashash joyi")
    )
    register_add = models.CharField(
        max_length=255, null=True, blank=True, verbose_name=_("Ro'yxatdan o'tgan manzil")
    )
    last_add = models.CharField(
        max_length=255, null=True, blank=True, verbose_name=_("Oxirgi yashash manzili")
    )
    phone = models.CharField(
        max_length=20, unique=True, null=True, blank=True, verbose_name=_("Telefon raqami")
    )
    family_info = models.TextField(
        null=True, blank=True, verbose_name=_("Oila a'zolari haqidagi ma'lumotlar")
    )
    emergency_contact_person = models.CharField(
        max_length=255,
        null=True,
        blank=True,
        verbose_name=_("Favqulodda aloqada bo'ladigan shaxs"),
    )

    class Meta:
        abstract = True

    def __str__(self):
        return self.full_name
