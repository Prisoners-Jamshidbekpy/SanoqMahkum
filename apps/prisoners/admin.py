from __future__ import annotations

from django.contrib import admin

from .models import (
    CriminalArticle,
    Disability,
    Disease,
    ObjectTypePrisonerStatus,
    Prisoner,
    PrisonerArticle,
    PrisonerDisease,
    PrisonerStatus,
    Sentence_Term,
)


class CreatedUpdatedAdminMixin:
    readonly_fields = ("created_at", "updated_at")


class PrisonerArticleInline(admin.TabularInline):
    model = PrisonerArticle
    extra = 0
    autocomplete_fields = ("criminal_article",)
    show_change_link = True


class PrisonerDiseaseInline(admin.TabularInline):
    model = PrisonerDisease
    extra = 0
    autocomplete_fields = ("disease",)
    show_change_link = True


class SentenceTermInline(admin.TabularInline):
    model = Sentence_Term
    extra = 0
    show_change_link = True


@admin.register(Disability)
class DisabilityAdmin(CreatedUpdatedAdminMixin, admin.ModelAdmin):
    list_display = ("id", "type_name", "created_at", "updated_at")
    search_fields = ("type_name",)
    ordering = ("type_name",)


@admin.register(Prisoner)
class PrisonerAdmin(CreatedUpdatedAdminMixin, admin.ModelAdmin):
    list_display = (
        "id",
        "full_name",
        "phone",
        "danger_level",
        "escape_attempts",
        "date_of_sentencing",
        "disability",
        "created_at",
    )
    list_filter = ("danger_level", "gender", "disability", "date_of_sentencing")
    search_fields = (
        "full_name",
        "first_name",
        "last_name",
        "father_name",
        "phone",
        "pinfl",
        "passport_id",
    )
    date_hierarchy = "date_of_sentencing"
    autocomplete_fields = ("disability",)
    inlines = (PrisonerArticleInline, PrisonerDiseaseInline, SentenceTermInline)
    ordering = ("-id",)

    fieldsets = (
        (
            "Shaxsiy ma'lumotlar",
            {
                "fields": (
                    "full_name",
                    ("first_name", "last_name", "father_name"),
                    ("gender", "birth_date"),
                    ("citizenship", "nationality"),
                    ("pinfl", "passport_id"),
                    "birthplace",
                    "photo",
                    ("permanent_residence", "register_add", "last_add"),
                    ("phone",),
                    "family_info",
                    "emergency_contact_person",
                    "extra_data",
                )
            },
        ),
        (
            "Jazo / xavflilik",
            {
                "fields": (
                    "date_of_sentencing",
                    "disability",
                    ("escape_attempts", "danger_level"),
                    "psychological_evaluation",
                )
            },
        ),
        ("Biometrik", {"fields": ("faceid", "fingerprint")}),
        ("Tizim", {"fields": ("created_at", "updated_at")}),
    )


class PrisonerArticleForCriminalArticleInline(admin.TabularInline):
    model = PrisonerArticle
    extra = 0
    autocomplete_fields = ("prisoner",)
    show_change_link = True


@admin.register(CriminalArticle)
class CriminalArticleAdmin(CreatedUpdatedAdminMixin, admin.ModelAdmin):
    list_display = ("id", "article_number", "created_at", "updated_at")
    search_fields = ("article_number", "description")
    ordering = ("article_number",)
    inlines = (PrisonerArticleForCriminalArticleInline,)


class PrisonerDiseaseForDiseaseInline(admin.TabularInline):
    model = PrisonerDisease
    extra = 0
    autocomplete_fields = ("prisoner",)
    show_change_link = True


@admin.register(Disease)
class DiseaseAdmin(CreatedUpdatedAdminMixin, admin.ModelAdmin):
    list_display = ("id", "name", "created_at", "updated_at")
    search_fields = ("name", "description")
    ordering = ("name",)
    inlines = (PrisonerDiseaseForDiseaseInline,)


@admin.register(PrisonerArticle)
class PrisonerArticleAdmin(CreatedUpdatedAdminMixin, admin.ModelAdmin):
    list_display = ("id", "prisoner", "criminal_article", "date_of_conviction", "created_at")
    list_filter = ("date_of_conviction",)
    search_fields = ("prisoner__full_name", "prisoner__phone", "criminal_article__article_number")
    autocomplete_fields = ("prisoner", "criminal_article")
    date_hierarchy = "date_of_conviction"
    ordering = ("-id",)
    list_select_related = ("prisoner", "criminal_article")


@admin.register(PrisonerDisease)
class PrisonerDiseaseAdmin(CreatedUpdatedAdminMixin, admin.ModelAdmin):
    list_display = ("id", "prisoner", "disease", "diagnosis_date", "created_at")
    list_filter = ("diagnosis_date",)
    search_fields = ("prisoner__full_name", "prisoner__phone", "disease__name")
    autocomplete_fields = ("prisoner", "disease")
    date_hierarchy = "diagnosis_date"
    ordering = ("-id",)
    list_select_related = ("prisoner", "disease")


@admin.register(Sentence_Term)
class SentenceTermAdmin(CreatedUpdatedAdminMixin, admin.ModelAdmin):
    list_display = (
        "id",
        "prisoner",
        "term_years",
        "term_months",
        "term_days",
        "term_text",
        "created_at",
    )
    search_fields = ("prisoner__full_name", "prisoner__phone", "term_text")
    autocomplete_fields = ("prisoner",)
    ordering = ("-id",)
    list_select_related = ("prisoner",)


class ObjectTypePrisonerStatusInline(admin.TabularInline):
    model = ObjectTypePrisonerStatus
    extra = 0
    autocomplete_fields = ("object_type",)
    show_change_link = True


@admin.register(PrisonerStatus)
class PrisonerStatusAdmin(CreatedUpdatedAdminMixin, admin.ModelAdmin):
    list_display = ("id", "name", "object_types_count", "created_at", "updated_at")
    search_fields = ("name", "additional_info")
    ordering = ("name",)
    inlines = (ObjectTypePrisonerStatusInline,)

    fieldsets = (
        (
            "Asosiy",
            {"fields": ("name", "additional_info")},
        ),
        ("Tizim", {"fields": ("created_at", "updated_at")}),
    )

    @admin.display(description="Obyekt turlari")
    def object_types_count(self, obj: PrisonerStatus) -> int:
        return obj.object_types.count()

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.prefetch_related("object_types")
