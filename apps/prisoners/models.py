from datetime import date

from dateutil.relativedelta import relativedelta
from django.db import models

from apps.base.models import BaseModel, BaseUser
from apps.common.models import Colony, Object, ObjectType, Province, Region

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

    # place object
    region = models.ForeignKey(
        Region, on_delete=models.RESTRICT, null=True, blank=True, verbose_name="Viloyat"
    )
    province = models.ForeignKey(
        Province, on_delete=models.RESTRICT, null=True, blank=True, verbose_name="Tuman"
    )
    colony = models.ForeignKey(
        Colony, on_delete=models.RESTRICT, null=True, blank=True, verbose_name="Koloniya"
    )
    place_object = models.ForeignKey(
        Object, on_delete=models.RESTRICT, null=True, blank=True, verbose_name="Obyekt"
    )

    # Mahkum statusi: active bo‘lmasligi yoki maxsus holat (qidiruvda, uchrashuvda, ...)
    status = models.ForeignKey(
        "PrisonerStatus",
        on_delete=models.RESTRICT,
        null=True,
        blank=True,
        verbose_name="Mahkum statusi",
    )

    # Active status: whether the prisoner is currently active (not released or deceased)
    active_prisoner = models.BooleanField(
        default=True,
        verbose_name="Holati",
        help_text=(
            "Agar mahkum faol bo'lsa, bu maydon belgilangan bo'lishi kerak. "
            "Agar mahkum ozod qilingan yoki vafot etgan bo'lsa, bu maydon belgilanmagan "
            "bo'lishi kerak."
        ),
    )

    # Integration with external systems (e.g., OneId) for additional prisoner information
    extra_data = models.JSONField(
        null=True, blank=True, verbose_name="Qo'shimcha ma'lumotlar"
    )  # For integration with external systems like OneId

    class Meta:
        verbose_name = "Mahkum"
        verbose_name_plural = "Mahkumlar"

    # Sentence end date = sentencing date + latest term
    @property
    def exp_date_of_sentence(self) -> date | None:
        term_obj = self.sentence_terms.order_by("-created_at").first()
        if not term_obj:
            return None

        years = term_obj.term_years or 0
        months = term_obj.term_months or 0
        days = term_obj.term_days or 0
        return self.date_of_sentencing + relativedelta(years=years, months=months, days=days)

    def __str__(self):
        return f"{self.first_name} {self.last_name}"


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
    term_years = models.PositiveIntegerField(
        null=True,
        blank=True,
        verbose_name="Jazo muddati (yil)",
        help_text="Masalan: 2",
    )
    term_months = models.PositiveIntegerField(
        null=True,
        blank=True,
        verbose_name="Jazo muddati (oy)",
        help_text="Masalan: 6",
    )
    term_days = models.PositiveIntegerField(
        null=True,
        blank=True,
        verbose_name="Jazo muddati (kun)",
        help_text="Masalan: 15",
    )
    term_text = models.CharField(
        max_length=255,
        blank=True,
        default="",
        verbose_name="Jazo muddati (matn)",
    )

    class Meta:
        verbose_name = "Jazo muddati"
        verbose_name_plural = "Jazo muddatlari"

    def __str__(self):
        if self.term_months or self.term_days:
            return f"{self.prisoner} - {self.term_months or 0} oy {self.term_days or 0} kun"
        return f"{self.prisoner} - {self.term_text}"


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


class PrisonerStatus(BaseModel):
    """Prisoner status model."""

    name = models.CharField(
        max_length=255,
        verbose_name="Status nomi",
        help_text="Masalan: Uzoq muddatli uchrashuvda, qidiruvda...",
    )
    additional_info = models.TextField(null=True, blank=True, verbose_name="Qo'shimcha ma'lumotlar")
    object_types = models.ManyToManyField(
        ObjectType,
        related_name="prisoner_statuses",
        blank=True,
        verbose_name="Shartnoma obyekt turlari",
        through="ObjectTypePrisonerStatus",
    )

    class Meta:
        verbose_name = "Mahkum statusi"
        verbose_name_plural = "Mahkum statuslar"

    def __str__(self):
        return self.name


class ObjectTypePrisonerStatus(BaseModel):
    """Through model for ObjectType and PrisonerStatus."""

    prisoner_status = models.ForeignKey(
        PrisonerStatus, on_delete=models.RESTRICT, verbose_name="Mahkum statusi"
    )
    object_type = models.ForeignKey(
        ObjectType, on_delete=models.RESTRICT, verbose_name="Shartnoma obyekt turi"
    )

    class Meta:
        verbose_name = "Mahkum statusi va Shartnoma obyekt turi"
        verbose_name_plural = "Mahkum statuslari va Shartnoma obyekt turlari"
        unique_together = ("prisoner_status", "object_type")

    def __str__(self):
        return f"{self.prisoner_status} - {self.object_type}"
