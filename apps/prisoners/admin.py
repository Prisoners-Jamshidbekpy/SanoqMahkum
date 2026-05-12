from __future__ import annotations

from django.contrib import admin
from django.utils.translation import gettext_lazy as _

from apps.common.autocomplete.forms import PrisonerAutocompleteForm
from apps.employes.admin_role_scope import RoleScopedAdminMixin

from .models import (
    CriminalArticle,
    Disability,
    Disease,
    ObjectTypePrisonerStatus,
    Prisoner,
    PrisonerArticle,
    PrisonerDisease,
    PrisonerPropensity,
    Propensity,
    Sentence_Term,
)


class CreatedUpdatedAdminMixin:
    readonly_fields = ("created_at", "updated_at")


class PrisonerArticleInline(RoleScopedAdminMixin, admin.TabularInline):
    model = PrisonerArticle
    extra = 0
    autocomplete_fields = ("criminal_article",)
    show_change_link = True


class PrisonerDiseaseInline(RoleScopedAdminMixin, admin.TabularInline):
    model = PrisonerDisease
    extra = 0
    autocomplete_fields = ("disease",)
    show_change_link = True


class SentenceTermInline(RoleScopedAdminMixin, admin.TabularInline):
    model = Sentence_Term
    extra = 0
    show_change_link = True


class PrisonerPropensityInline(RoleScopedAdminMixin, admin.TabularInline):
    model = PrisonerPropensity
    extra = 0
    autocomplete_fields = ("propensity",)
    show_change_link = True


@admin.register(Disability)
class DisabilityAdmin(RoleScopedAdminMixin, CreatedUpdatedAdminMixin, admin.ModelAdmin):
    list_display = ("id", "type_name", "created_at", "updated_at")
    search_fields = ("type_name",)
    ordering = ("type_name",)


@admin.register(Prisoner)
class PrisonerAdmin(RoleScopedAdminMixin, CreatedUpdatedAdminMixin, admin.ModelAdmin):
    form = PrisonerAutocompleteForm
    list_display = (
        "id",
        "full_name",
        "face_employee_no",
        "phone",
        "region",
        "province",
        "colony",
        "smena",
        "place_object",
        "status",
        "gender",
        "danger_level",
        "escape_attempts",
        "date_of_sentencing",
        "active_prisoner",
        "disability",
        "created_at",
    )

    list_display_links = ("id", "full_name")
    list_editable = ("status", "smena")
    
    list_filter = (
        "active_prisoner",
        "danger_level",
        "gender",
        "region",
        "province",
        "colony",
        "place_object",
        "status",
        "disability",
        "propensities",
        "date_of_sentencing",
        "smena",
    )
    search_fields = (
        "full_name",
        "first_name",
        "last_name",
        "father_name",
        "phone",
        "face_employee_no",
        "pinfl",
        "smena",
        "passport_id",
        "region__name",
        "province__name",
        "colony__name",
        "place_object__name",
        "status__name",
        "propensities__name",
    )
    date_hierarchy = "date_of_sentencing"
    autocomplete_fields = (
        "disability",
        "status",
    )
    inlines = (
        PrisonerArticleInline,
        PrisonerDiseaseInline,
        PrisonerPropensityInline,
        SentenceTermInline,
    )
    ordering = ("-id",)
    list_select_related = (
        "region",
        "province",
        "colony",
        "place_object",
        "status",
        "disability",
    )

    fieldsets = (
        (
            _("Shaxsiy ma'lumotlar"),
            {
                "fields": (
                    ("pinfl", "passport_id"),
                    "full_name",
                    ("first_name", "last_name", "father_name"),
                    ("gender", "birth_date"),
                    ("citizenship", "nationality"),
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
            _("Joylashuv"),
            {
                "fields": (
                    ("region", "province"),
                    ("colony", "place_object"),
                    "status",
                    "active_prisoner",
                    "smena",
                )
            },
        ),
        (
            _("Jazo / xavflilik"),
            {
                "fields": (
                    "date_of_sentencing",
                    "disability",
                    ("escape_attempts", "danger_level"),
                    "psychological_evaluation",
                )
            },
        ),
        (_("Biometrik"), {"fields": ("face_employee_no", "faceid_photo", "faceid", "fingerprint")}),
        (_("Tizim"), {"fields": ("created_at", "updated_at")}),
    )


class PrisonerArticleForCriminalArticleInline(RoleScopedAdminMixin, admin.TabularInline):
    model = PrisonerArticle
    extra = 0
    autocomplete_fields = ("prisoner",)
    show_change_link = True


@admin.register(CriminalArticle)
class CriminalArticleAdmin(RoleScopedAdminMixin, CreatedUpdatedAdminMixin, admin.ModelAdmin):
    list_display = ("id", "article_number", "created_at", "updated_at")
    search_fields = ("article_number", "description")
    ordering = ("article_number",)
    inlines = (PrisonerArticleForCriminalArticleInline,)


class PrisonerDiseaseForDiseaseInline(RoleScopedAdminMixin, admin.TabularInline):
    model = PrisonerDisease
    extra = 0
    autocomplete_fields = ("prisoner",)
    show_change_link = True


@admin.register(Disease)
class DiseaseAdmin(RoleScopedAdminMixin, CreatedUpdatedAdminMixin, admin.ModelAdmin):
    list_display = ("id", "name", "created_at", "updated_at")
    search_fields = ("name", "description")
    ordering = ("name",)
    inlines = (PrisonerDiseaseForDiseaseInline,)


class PrisonerPropensityForPropensityInline(RoleScopedAdminMixin, admin.TabularInline):
    model = PrisonerPropensity
    extra = 0
    autocomplete_fields = ("prisoner",)
    show_change_link = True


@admin.register(Propensity)
class PropensityAdmin(RoleScopedAdminMixin, CreatedUpdatedAdminMixin, admin.ModelAdmin):
    list_display = ("id", "name", "degree", "created_at", "updated_at")
    list_filter = ("degree",)
    search_fields = ("name", "degree", "description")
    ordering = ("name",)
    inlines = (PrisonerPropensityForPropensityInline,)


@admin.register(PrisonerPropensity)
class PrisonerPropensityAdmin(RoleScopedAdminMixin, CreatedUpdatedAdminMixin, admin.ModelAdmin):
    list_display = ("id", "prisoner", "propensity", "created_at")
    search_fields = ("prisoner__full_name", "prisoner__phone", "propensity__name")
    autocomplete_fields = ("prisoner", "propensity")
    ordering = ("-id",)
    list_select_related = ("prisoner", "propensity")


@admin.register(PrisonerArticle)
class PrisonerArticleAdmin(RoleScopedAdminMixin, CreatedUpdatedAdminMixin, admin.ModelAdmin):
    list_display = ("id", "prisoner", "criminal_article", "date_of_conviction", "created_at")
    list_filter = ("date_of_conviction",)
    search_fields = ("prisoner__full_name", "prisoner__phone", "criminal_article__article_number")
    autocomplete_fields = ("prisoner", "criminal_article")
    date_hierarchy = "date_of_conviction"
    ordering = ("-id",)
    list_select_related = ("prisoner", "criminal_article")


@admin.register(PrisonerDisease)
class PrisonerDiseaseAdmin(RoleScopedAdminMixin, CreatedUpdatedAdminMixin, admin.ModelAdmin):
    list_display = ("id", "prisoner", "disease", "diagnosis_date", "created_at")
    list_filter = ("diagnosis_date",)
    search_fields = ("prisoner__full_name", "prisoner__phone", "disease__name")
    autocomplete_fields = ("prisoner", "disease")
    date_hierarchy = "diagnosis_date"
    ordering = ("-id",)
    list_select_related = ("prisoner", "disease")


@admin.register(Sentence_Term)
class SentenceTermAdmin(RoleScopedAdminMixin, CreatedUpdatedAdminMixin, admin.ModelAdmin):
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


class ObjectTypePrisonerStatusInline(RoleScopedAdminMixin, admin.TabularInline):
    model = ObjectTypePrisonerStatus
    extra = 0
    autocomplete_fields = ("object_type",)
    show_change_link = True


# @admin.register(PrisonerStatus)
# class PrisonerStatusAdmin(CreatedUpdatedAdminMixin, admin.ModelAdmin):
#     list_display = ("id", "name", "object_types_count", "created_at", "updated_at")
#     search_fields = ("name", "additional_info")
#     ordering = ("name",)
#     inlines = (ObjectTypePrisonerStatusInline,)

#     fieldsets = (
#         (
#             _("Asosiy"),
#             {"fields": ("name", "additional_info")},
#         ),
#         (_("Tizim"), {"fields": ("created_at", "updated_at")}),
#     )

#     @admin.display(description=_("Obyekt turlari"))
#     def object_types_count(self, obj: PrisonerStatus) -> int:
#         return obj.object_types.count()

#     def get_queryset(self, request):
#         qs = super().get_queryset(request)
#         return qs.prefetch_related("object_types")
