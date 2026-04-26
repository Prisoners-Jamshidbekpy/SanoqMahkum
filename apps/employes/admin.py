from __future__ import annotations

from contextlib import suppress
from typing import ClassVar

from django import forms
from django.apps import apps as django_apps
from django.contrib import admin
from django.contrib.auth.admin import GroupAdmin as DjangoGroupAdmin
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.forms import UserChangeForm, UserCreationForm
from django.contrib.auth.models import Group, Permission
from django.utils.translation import get_language
from django.utils.translation import gettext_lazy as _

from apps.common.admin_chained import ChainedLocationAdminMixin
from apps.common.admin_forms import limit_chained_field_queryset, set_chained_field_widget

from .models import Employe, GroupTranslation

with suppress(admin.sites.NotRegistered):
    admin.site.unregister(Group)


class EmployeCreationForm(UserCreationForm):
    _chained_url_map: ClassVar[dict[str, dict[str, str]]] = {}

    class Meta(UserCreationForm.Meta):
        model = Employe
        fields = ("phone",)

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
            field_name="object",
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


class EmployeChangeForm(UserChangeForm):
    _chained_url_map: ClassVar[dict[str, dict[str, str]]] = {}

    class Meta(UserChangeForm.Meta):
        model = Employe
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
            field_name="object",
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


class PermissionSelectWidget(forms.CheckboxSelectMultiple):
    template_name = "admin/widgets/searchable_checkbox_select.html"


class PermissionMultipleChoiceField(forms.ModelMultipleChoiceField):
    ACTION_LABELS: ClassVar[dict[str, str]] = {
        "add": _("Qo'shish"),
        "change": _("O'zgartirish"),
        "delete": _("O'chirish"),
        "view": _("Ko'rish"),
    }

    def label_from_instance(self, obj: Permission) -> str:
        app_name = obj.content_type.app_label
        model_name = obj.content_type.model
        model_class = obj.content_type.model_class()

        try:
            app_config = django_apps.get_app_config(obj.content_type.app_label)
            app_name = str(app_config.verbose_name)
        except LookupError:
            app_name = obj.content_type.app_label.replace("_", " ").title()

        if model_class is not None:
            model_name = str(model_class._meta.verbose_name)
        else:
            model_name = obj.content_type.name

        action = self._get_action_label(obj)
        return f"{app_name} | {model_name} | {action}"

    def _get_action_label(self, obj: Permission) -> str:
        codename = obj.codename
        for prefix, label in self.ACTION_LABELS.items():
            if codename.startswith(f"{prefix}_"):
                return str(label)
        return obj.name


class GroupAdminForm(forms.ModelForm):
    name_uz = forms.CharField(label=_("Nomi [uz]"), max_length=150)
    name_uz_cyrl = forms.CharField(label=_("Nomi [uz-cyrl]"), max_length=150, required=False)
    name_ru = forms.CharField(label=_("Nomi [ru]"), max_length=150, required=False)
    permissions = PermissionMultipleChoiceField(
        label=_("Permissions"),
        queryset=Permission.objects.select_related("content_type").order_by(
            "content_type__app_label",
            "content_type__model",
            "codename",
        ),
        required=False,
        widget=PermissionSelectWidget,
    )

    class Meta:
        model = Group
        fields = ("permissions",)

    class Media:
        css: ClassVar[dict[str, tuple[str, ...]]] = {"all": ("css/admin-group-permissions.css",)}
        js: ClassVar[tuple[str, ...]] = ("js/admin-group-permissions.js",)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["name_uz"].initial = self.instance.name
        self.fields["permissions"].queryset = Permission.objects.select_related(
            "content_type"
        ).order_by(
            "content_type__app_label",
            "content_type__model",
            "codename",
        )
        translation = getattr(self.instance, "translation", None)
        if translation is not None:
            self.fields["name_uz_cyrl"].initial = translation.name_uz_cyrl
            self.fields["name_ru"].initial = translation.name_ru

    def clean_name_uz(self) -> str:
        value = self.cleaned_data["name_uz"].strip()
        exists = Group.objects.exclude(pk=self.instance.pk).filter(name=value).exists()
        if exists:
            raise forms.ValidationError(_("Bu lotin nomli guruh allaqachon mavjud."))
        return value

    def save(self, commit=True):
        instance = super().save(commit=False)
        instance.name = self.cleaned_data["name_uz"]
        if commit:
            instance.save()
            self.save_m2m()
            GroupTranslation.objects.update_or_create(
                group=instance,
                defaults={
                    "name_uz_cyrl": self.cleaned_data["name_uz_cyrl"],
                    "name_ru": self.cleaned_data["name_ru"],
                },
            )
        return instance


@admin.register(Employe)
class EmployeAdmin(ChainedLocationAdminMixin, UserAdmin):
    add_form = EmployeCreationForm
    form = EmployeChangeForm
    model = Employe

    list_display = (
        "id",
        "phone",
        "full_name",
        "role",
        "region",
        "province",
        "colony",
        "object",
        "title",
        "division",
        "position",
        "is_staff",
        "is_active",
    )
    list_filter = (
        "role",
        "title",
        "division",
        "position",
        "gender",
        "region",
        "province",
        "colony",
        "object",
        "is_staff",
        "is_superuser",
        "is_active",
        "groups",
    )
    search_fields = (
        "phone",
        "full_name",
        "first_name",
        "last_name",
        "father_name",
        "pinfl",
        "passport_id",
        "region__name",
        "province__name",
        "colony__name",
        "object__name",
    )
    ordering = ("-id",)

    readonly_fields = ("last_login", "date_joined", "created_at", "updated_at")

    fieldsets = (
        (None, {"fields": ("phone", "password")}),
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
                    ("emergency_contact_person",),
                    "family_info",
                    "extra_data",
                )
            },
        ),
        (_("Lavozim"), {"fields": (("role", "title"), ("division", "position"))}),
        (
            _("Ish joyi"),
            {
                "fields": (
                    ("region", "province"),
                    ("colony", "object"),
                )
            },
        ),
        (_("Biometrik"), {"fields": ("faceid", "fingerprint")}),
        (
            _("Ruxsatlar"),
            {"fields": ("is_active", "is_staff", "is_superuser", "groups", "user_permissions")},
        ),
        (
            _("Muhim sanalar"),
            {"fields": ("last_login", "date_joined", "created_at", "updated_at")},
        ),
    )

    add_fieldsets = (
        (
            None,
            {
                "classes": ("wide",),
                "fields": (
                    "phone",
                    "password1",
                    "password2",
                    "full_name",
                    ("first_name", "last_name", "father_name"),
                    ("gender", "birth_date"),
                    ("citizenship", "nationality"),
                    ("pinfl", "passport_id"),
                    "birthplace",
                    ("permanent_residence", "register_add", "last_add"),
                    "emergency_contact_person",
                    "family_info",
                    ("region", "province"),
                    ("colony", "object"),
                    ("role", "title"),
                    ("division", "position"),
                    "is_staff",
                    "is_active",
                ),
            },
        ),
    )

    filter_horizontal = ("groups", "user_permissions")


@admin.register(Group)
class GroupAdmin(DjangoGroupAdmin):
    form = GroupAdminForm
    list_display = ("localized_name", "name")
    search_fields = ("name", "translation__name_uz_cyrl", "translation__name_ru")
    fieldsets = (
        (
            None,
            {
                "fields": (
                    "name_uz",
                    "name_uz_cyrl",
                    "name_ru",
                    "permissions",
                )
            },
        ),
    )
    filter_horizontal = ()

    @admin.display(description=_("Nomi"))
    def localized_name(self, obj: Group) -> str:
        language = get_language() or "uz"
        translation = getattr(obj, "translation", None)
        if translation is None:
            return obj.name
        if language.startswith("ru") and translation.name_ru:
            return translation.name_ru
        if language.startswith("uz-cyrl") and translation.name_uz_cyrl:
            return translation.name_uz_cyrl
        return obj.name
