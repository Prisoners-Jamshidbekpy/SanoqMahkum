from django.db import models

from apps.base.models import BaseModel, BaseUser

from .choices import DangerLevel

# Create your models here.


# Disability model for prisoners with disabilities
class Disability(BaseModel):
    """Disability model."""

    type_name = models.CharField(max_length=255, verbose_name="Nogironlik turi")
    additional_info = models.TextField(null=True, blank=True, verbose_name="Qo'shimcha ma'lumotlar")

    class Meta:
        verbose_name = "Nogironlik"
        verbose_name_plural = "Nogironliklar"

    def __str__(self):
        return self.type_name


# Prisoner model: sentencing, disability, escape attempts, danger level.
class Prisoner(BaseUser):
    """Prisoner model."""

    # Override phone field to make it unique and required for prisoners
    phone = models.CharField(
        max_length=20, unique=True, null=True, blank=True, verbose_name="Telefon raqami"
    )

    # Date of sentencing
    date_of_sentencing = models.DateField(verbose_name="Jazo boshlanish sanasi")

    # Disability information
    disability = models.ForeignKey(Disability, on_delete=models.SET_NULL, null=True, blank=True)

    # escape attempts
    escape_attempts = models.IntegerField(default=0, verbose_name="Qochish urinishlari soni")

    # category of danger
    danger_level = models.CharField(
        max_length=10,
        choices=DangerLevel.choices,
        default=DangerLevel.LOW,
        verbose_name="Xavf darajasi",
    )

    # psychological evaluation results
    psychological_evaluation = models.TextField(
        null=True, blank=True, verbose_name="Psixologik baholash natijalari"
    )

    # Integration with external systems (e.g., OneId) for additional prisoner information
    extra_data = models.JSONField(
        null=True, blank=True, verbose_name="Qo'shimcha ma'lumotlar"
    )  # For integration with external systems like OneId

    # place object
    # pass
    # Belgi

    class Meta:
        verbose_name = "Mahkum"
        verbose_name_plural = "Mahkumlar"


# Criminal article model: M2M to prisoners via through model (stores conviction date).
class CriminalArticle(BaseModel):
    """Criminal article model."""

    article_number = models.CharField(max_length=255, verbose_name="Jinoyat modda raqami")
    description = models.TextField()
    prisoner = models.ManyToManyField(
        Prisoner, related_name="criminal_articles", through="PrisonerArticle", blank=True
    )

    class Meta:
        verbose_name = "Jinoyat moddasi"
        verbose_name_plural = "Jinoyat moddalari"

    def __str__(self):
        return self.article_number


# Through model for Prisoner and CriminalArticle
class PrisonerArticle(BaseModel):
    """Through model for Prisoner and CriminalArticle."""

    prisoner = models.ForeignKey(
        Prisoner,
        on_delete=models.CASCADE,
        related_name="prisoner_articles",
        blank=True,
        verbose_name="Mahkum",
    )
    criminal_article = models.ForeignKey(
        CriminalArticle,
        on_delete=models.CASCADE,
        related_name="prisoner_articles",
        blank=True,
        verbose_name="Jinoyat moddasi",
    )
    date_of_conviction = models.DateField(
        null=True, blank=True, verbose_name="Qaror qabul qilingan sana"
    )

    class Meta:
        verbose_name = "Mahkum va Jinoyat moddasi"
        verbose_name_plural = "Mahkumlar va Jinoyat moddalari"

    def __str__(self):
        return f"{self.prisoner} - {self.criminal_article}"


# Sentence term model: tracks sentence duration/conditions.
class Sentence_Term(BaseModel):
    """Sentence term model."""

    prisoner = models.ForeignKey(
        Prisoner, on_delete=models.CASCADE, related_name="sentence_terms", verbose_name="Mahkum"
    )
    term = models.CharField(max_length=255, verbose_name="Jazo muddati")

    # Belgi
    class Meta:
        verbose_name = "Jazo muddati"
        verbose_name_plural = "Jazo muddatlari"

    def __str__(self):
        return f"{self.prisoner} - {self.term}"


# Disease model: tracks prisoners' health conditions (M2M via through model).
class Disease(BaseModel):
    """Disease model."""

    name = models.CharField(max_length=255, verbose_name="Kasallik nomi")
    description = models.TextField(null=True, blank=True)
    prisoners = models.ManyToManyField(
        Prisoner,
        related_name="diseases",
        through="PrisonerDisease",
        blank=True,
        verbose_name="Mahkumlar",
    )

    class Meta:
        verbose_name = "Kasallik"
        verbose_name_plural = "Kasalliklar"

    def __str__(self):
        return self.name


# Through model for Prisoner and Disease: stores diagnosis date.
class PrisonerDisease(BaseModel):
    """Through model for Prisoner and Disease."""

    prisoner = models.ForeignKey(Prisoner, on_delete=models.CASCADE, verbose_name="Mahkum")
    disease = models.ForeignKey(Disease, on_delete=models.CASCADE, verbose_name="Kasallik")
    diagnosis_date = models.DateField(null=True, blank=True, verbose_name="Diagnoz qilingan sana")

    class Meta:
        verbose_name = "Mahkum va Kasallik"
        verbose_name_plural = "Mahkumlar va Kasalliklar"

    def __str__(self):
        return f"{self.prisoner} - {self.disease}"
