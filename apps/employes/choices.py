from django.db import models


class Role(models.TextChoices):
    """Roles for employees"""

    SUPERADMIN = "SUPERADMIN", "Super Admin"
    GUIN = "GUIN", "Guin"
    MINTAQA_ADMIN = "MINTAQA_ADMIN", "Mintaqa Admin"
    KALONIYA_ADMIN = "KALONIYA_ADMIN", "Kaloniya Admin"
    INSPEKTOR = "INSPEKTOR", "Inspektor"
    MINTAQA = "MINTAQA", "Mintaqa"
    MANZIL_KOLONIYA = "MANZIL_KOLONIYA", "Manzil Koloniya"


class EmployeTitle(models.TextChoices):
    """Titles for employees"""

    ODDIY_ASKAR = "ODDIY_ASKAR", "Oddiy Askar"
    KICHIK_SERJANT = "KICHIK_SERJANT", "Kichik Serjant"
    SERJANT = "SERJANT", "Serjant"
    KATTA_SERJANT = "KATTA_SERJANT", "Katta Serjant"
    LEYTINANT = "LEYTINANT", "Leytinant"
    KATTA_LEYTINANAT = "KATTA_LEYTINANAT", "Katta Leytinant"
    KAPITAN = "KAPITAN", "Kapitan"
    MAYOR = "MAYOR", "Mayor"
    PODPOLKOVNIK = "PODPOLKOVNIK", "Podpolkovnik"
    POLKOVNIK = "POLKOVNIK", "Polkovnik"
    GENERAL_MAYOR = "GENERAL_MAYOR", "General Mayor"
    GENERAL_LEYTINANT = "GENERAL_LEYTINANT", "General Leytinant"
    GENERAL_POLKOVNIK = "GENERAL_POLKOVNIK", "General Polkovnik"
