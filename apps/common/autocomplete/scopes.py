"""Autocomplete ro‘yxatlari uchun admin bilan bir xil rol kesimi."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from django.db.models import QuerySet
    from django.http import HttpRequest


def autocomplete_scope(qs: QuerySet, request: HttpRequest) -> QuerySet:
    from apps.employes.admin_role_scope import scope_queryset_for_model

    user = request.user
    model = qs.model
    return scope_queryset_for_model(qs, user, model)
