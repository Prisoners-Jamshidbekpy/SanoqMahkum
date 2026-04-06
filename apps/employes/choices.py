from django.db import models
from django.utils.translation import gettext_lazy as _


class Role(models.TextChoices):
    """Roles for employees"""

    SUPERADMIN = "SUPERADMIN", _("Super Admin")
    GUIN = "GUIN", _("Guin")
    MINTAQA_ADMIN = "MINTAQA_ADMIN", _("Mintaqa Admin")
    KALONIYA_ADMIN = "KALONIYA_ADMIN", _("Kaloniya Admin")
    INSPEKTOR = "INSPEKTOR", _("Inspektor")
    MINTAQA = "MINTAQA", _("Mintaqa")
    MANZIL_KOLONIYA = "MANZIL_KOLONIYA", _("Manzil Koloniya")


class EmployeTitle(models.TextChoices):
    """Titles for employees"""

    ODDIY_ASKAR = "ODDIY_ASKAR", _("Oddiy Askar")
    KICHIK_SERJANT = "KICHIK_SERJANT", _("Kichik Serjant")
    SERJANT = "SERJANT", _("Serjant")
    KATTA_SERJANT = "KATTA_SERJANT", _("Katta Serjant")
    LEYTINANT = "LEYTINANT", _("Leytinant")
    KATTA_LEYTINANAT = "KATTA_LEYTINANAT", _("Katta Leytinant")
    KAPITAN = "KAPITAN", _("Kapitan")
    MAYOR = "MAYOR", _("Mayor")
    PODPOLKOVNIK = "PODPOLKOVNIK", _("Podpolkovnik")
    POLKOVNIK = "POLKOVNIK", _("Polkovnik")
    GENERAL_MAYOR = "GENERAL_MAYOR", _("General Mayor")
    GENERAL_LEYTINANT = "GENERAL_LEYTINANT", _("General Leytinant")
    GENERAL_POLKOVNIK = "GENERAL_POLKOVNIK", _("General Polkovnik")
