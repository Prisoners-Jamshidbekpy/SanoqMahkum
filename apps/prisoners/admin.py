from __future__ import annotations

from typing import ClassVar

from django import forms
from django.contrib import admin
from django.utils.translation import gettext_lazy as _

from apps.common.admin_chained import ChainedLocationAdminMixin
from apps.common.admin_forms import limit_chained_field_queryset, set_chained_field_widget

from .models import (
    CriminalArticle,
    Disability,
    Disease,
    ObjectTypePrisonerStatus,
    Prisoner,
    PrisonerArticle,
    PrisonerDisease,
    Sentence_Term,
)


class CreatedUpdatedAdminMixin:
    readonly_fields = ("created_at", "updated_at")


class PrisonerAdminForm(forms.ModelForm):
    _chained_url_map: ClassVar[dict[str, dict[str, str]]] = {}

    class Meta:
        model = Prisoner
        fields = "__all__"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        limit_chained_field_queryset(
            self,
            field_name="province",
            parent_field_name="region",
            related_lookup="region_id",
        )
        limit_chained_field_queryset(
            self,
            field_name="colony",
            parent_field_name="province",
            related_lookup="province_id",
        )
        limit_chained_field_queryset(
            self,
            field_name="place_object",
            parent_field_name="colony",
            related_lookup="colony_id",
        )
        for field_name, config in self._chained_url_map.items():
            set_chained_field_widget(
                self,
                field_name=field_name,
                parent_field_name=config["parent"],
                url=config["url"],
            )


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
class PrisonerAdmin(ChainedLocationAdminMixin, CreatedUpdatedAdminMixin, admin.ModelAdmin):
    form = PrisonerAdminForm
    list_display = (
        "id",
        "full_name",
        "face_employee_no",
        "phone",
        "region",
        "province",
        "colony",
        "place_object",
        "status",
        "danger_level",
        "escape_attempts",
        "date_of_sentencing",
        "active_prisoner",
        "disability",
        "created_at",
    )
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
        "date_of_sentencing",
    )
    search_fields = (
        "full_name",
        "first_name",
        "last_name",
        "father_name",
        "phone",
        "face_employee_no",
        "pinfl",
        "passport_id",
        "region__name",
        "province__name",
        "colony__name",
        "place_object__name",
        "status__name",
    )
    date_hierarchy = "date_of_sentencing"
    autocomplete_fields = (
        "disability",
        "status",
    )
    inlines = (PrisonerArticleInline, PrisonerDiseaseInline, SentenceTermInline)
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
            _("Joylashuv"),
            {
                "fields": (
                    ("region", "province"),
                    ("colony", "place_object"),
                    "status",
                    "active_prisoner",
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
