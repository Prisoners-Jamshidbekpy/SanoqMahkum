from __future__ import annotations

from django import forms


def _coerce_pk(value):
    if value in (None, ""):
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def get_selected_related_id(form, field_name: str):
    if form.is_bound:
        return _coerce_pk(form.data.get(form.add_prefix(field_name)))

    initial_value = form.initial.get(field_name)
    initial_id = _coerce_pk(initial_value)
    if initial_id is not None:
        return initial_id

    return getattr(form.instance, f"{field_name}_id", None)


def limit_chained_field_queryset(
    form,
    *,
    field_name: str,
    parent_field_name: str,
    related_lookup: str,
):
    field = form.fields.get(field_name)
    if field is None:
        return

    parent_id = get_selected_related_id(form, parent_field_name)
    if parent_id is None:
        field.queryset = field.queryset.none()
        return

    field.queryset = field.queryset.filter(**{related_lookup: parent_id})


def set_chained_field_widget(
    form,
    *,
    field_name: str,
    parent_field_name: str,
    url: str,
):
    field = form.fields.get(field_name)
    if field is None:
        return

    field.widget = forms.Select(
        attrs={
            "data-chained-url": url,
            "data-parent-field": parent_field_name,
        }
    )
