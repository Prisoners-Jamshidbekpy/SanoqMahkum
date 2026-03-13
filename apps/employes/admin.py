from __future__ import annotations

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.forms import UserChangeForm, UserCreationForm

from .models import Employe


class EmployeCreationForm(UserCreationForm):
    class Meta(UserCreationForm.Meta):
        model = Employe
        fields = ("phone",)


class EmployeChangeForm(UserChangeForm):
    class Meta(UserChangeForm.Meta):
        model = Employe
        fields = "__all__"


@admin.register(Employe)
class EmployeAdmin(UserAdmin):
    add_form = EmployeCreationForm
    form = EmployeChangeForm
    model = Employe

    list_display = (
        "id",
        "phone",
        "full_name",
        "role",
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
    )
    ordering = ("-id",)

    readonly_fields = ("last_login", "date_joined", "created_at", "updated_at")

    fieldsets = (
        (None, {"fields": ("phone", "password")}),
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
                    ("emergency_contact_person",),
                    "family_info",
                    "extra_data",
                )
            },
        ),
        ("Lavozim", {"fields": (("role", "title"), ("division", "position"))}),
        ("Biometrik", {"fields": ("faceid", "fingerprint")}),
        (
            "Ruxsatlar",
            {"fields": ("is_active", "is_staff", "is_superuser", "groups", "user_permissions")},
        ),
        ("Muhim sanalar", {"fields": ("last_login", "date_joined", "created_at", "updated_at")}),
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
                    ("role", "title"),
                    ("division", "position"),
                    "is_staff",
                    "is_active",
                ),
            },
        ),
    )

    filter_horizontal = ("groups", "user_permissions")
