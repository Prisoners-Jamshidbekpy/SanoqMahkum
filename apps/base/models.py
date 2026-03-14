from django.db import models
from django.utils import timezone

from .choices import Gender
from .utils import generate_uuid


def media_upload_to(_instance, filename):
    return timezone.now().strftime(f"photos/%Y/%m/%d/{filename}")


def generate_passport_id() -> str:
    return f"AD-{generate_uuid()}"


class BaseModel(models.Model):
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Yaratilgan vaqti")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Yangilanган vaqti")

    class Meta:
        abstract = True


class Dummy(BaseModel):
    name = models.CharField(max_length=255, verbose_name="Nomi")

    def __str__(self):
        return self.name


class BaseUser(BaseModel):
    # Personal information
    first_name = models.CharField(max_length=255, verbose_name="Ism")
    last_name = models.CharField(max_length=255, verbose_name="Familiya")
    father_name = models.CharField(max_length=255, verbose_name="Otasining ismi")
    full_name = models.CharField(max_length=255, verbose_name="To'liq ism")
    gender = models.CharField(max_length=10, choices=Gender.choices, verbose_name="Jins")
    birth_date = models.DateField(null=True, blank=True, verbose_name="Tug'ilgan sana")
    citizenship = models.CharField(max_length=255, default="Uzbekistan", verbose_name="Fuqarolik")
    pinfl = models.CharField(
        max_length=255, unique=True, default=generate_uuid, verbose_name="PINFL"
    )
    passport_id = models.CharField(
        max_length=255,
        unique=True,
        default=generate_passport_id,
        verbose_name="Passport seriya va raqami",
    )
    birthplace = models.CharField(
        max_length=255, null=True, blank=True, verbose_name="Tug'ilgan joyi"
    )
    nationality = models.CharField(max_length=255, null=True, blank=True, verbose_name="Millati")
    photo = models.ImageField(upload_to=media_upload_to, null=True, blank=True, verbose_name="Rasm")

    # biometric data
    faceid = models.TextField(null=True, blank=True, verbose_name="FaceID")
    fingerprint = models.TextField(null=True, blank=True, verbose_name="Barmoq izi")

    # Address and call information
    permanent_residence = models.CharField(
        max_length=255, null=True, blank=True, verbose_name="Doimiy yashash joyi"
    )
    register_add = models.CharField(
        max_length=255, null=True, blank=True, verbose_name="Ro'yxatdan o'tgan manzil"
    )
    last_add = models.CharField(
        max_length=255, null=True, blank=True, verbose_name="Oxirgi yashash manzili"
    )
    phone = models.CharField(
        max_length=20, unique=True, null=True, blank=True, verbose_name="Telefon raqami"
    )
    family_info = models.TextField(
        null=True, blank=True, verbose_name="Oila a'zolari haqidagi ma'lumotlar"
    )
    emergency_contact_person = models.CharField(
        max_length=255, null=True, blank=True, verbose_name="Favqulodda aloqada bo'ladigan shaxs"
    )

    class Meta:
        abstract = True

    def __str__(self):
        return self.full_name
