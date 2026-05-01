"""Admin formlar uchun joylashuv Select2 widgetlari — bitta joydan qayta ishlatish."""

from __future__ import annotations

from dal_select2.widgets import ModelSelect2
from django import forms
from django.contrib.auth.forms import UserChangeForm
from django.urls import reverse_lazy

from apps.attendance.models import AttendanceObject, FaceIDDevice
from apps.employes.models import Employe
from apps.prisoners.models import Prisoner


def widgets_region_province_colony_object(
    *, object_field: str = "object"
) -> dict[str, ModelSelect2]:
    """Mintaqa → viloyat → koloniya → shartnoma obyekti (to‘liq zanjir)."""
    return {
        "region": ModelSelect2(url=reverse_lazy("common_autocomplete:region")),
        "province": ModelSelect2(
            url=reverse_lazy("common_autocomplete:province"),
            forward=["region"],
        ),
        "colony": ModelSelect2(
            url=reverse_lazy("common_autocomplete:colony"),
            forward=["region", "province"],
        ),
        object_field: ModelSelect2(
            url=reverse_lazy("common_autocomplete:contract-object"),
            forward=["region", "province", "colony"],
        ),
    }


def widgets_region_colony_object() -> dict[str, ModelSelect2]:
    """Mintaqa → koloniya → obyekt (viloyat bo‘lmagan modellar: FaceID, Yo‘qlama obyekti)."""
    return {
        "region": ModelSelect2(url=reverse_lazy("common_autocomplete:region")),
        "colony": ModelSelect2(
            url=reverse_lazy("common_autocomplete:colony"),
            forward=["region"],
        ),
        "object": ModelSelect2(
            url=reverse_lazy("common_autocomplete:contract-object"),
            forward=["region", "colony"],
        ),
    }


class EmployeAutocompleteChangeForm(UserChangeForm):
    class Meta(UserChangeForm.Meta):
        model = Employe
        fields = "__all__"
        widgets = widgets_region_province_colony_object(object_field="object")


class PrisonerAutocompleteForm(forms.ModelForm):
    class Meta:
        model = Prisoner
        fields = "__all__"
        widgets = widgets_region_province_colony_object(object_field="place_object")


class FaceIDDeviceAutocompleteForm(forms.ModelForm):
    class Meta:
        model = FaceIDDevice
        fields = "__all__"
        widgets = widgets_region_colony_object()


class AttendanceObjectAutocompleteForm(forms.ModelForm):
    class Meta:
        model = AttendanceObject
        fields = "__all__"
        widgets = widgets_region_colony_object()
