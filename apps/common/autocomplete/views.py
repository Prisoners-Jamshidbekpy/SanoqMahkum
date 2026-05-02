"""DAL Select2 JSON endpointlari — bitta joyda, forward zanjir bilan."""

from __future__ import annotations

from typing import Any, ClassVar

from dal_select2.views import Select2QuerySetView
from django.db.models import QuerySet

from apps.common.models import Colony, Object, Province, Region

from .scopes import autocomplete_scope


def _forward_pk(forwarded: dict[str, Any], *keys: str) -> int | None:
    """Forwarded qiymatdan birinchi to‘g‘ri int pk ni oladi."""
    for key in keys:
        raw = forwarded.get(key)
        if raw in (None, "", [], (), {}):
            continue
        if isinstance(raw, list):
            raw = raw[0] if raw else None
        try:
            return int(raw)
        except (TypeError, ValueError):
            continue
    return None


class _StaffSelect2QuerySetView(Select2QuerySetView):
    """Faqat staff; queryset model bo‘yicha to‘ldiriladi."""

    model = None
    paginate_by = 30
    #: Sahifalash uchun tartib majburiy (aks holda UnorderedObjectListWarning).
    order_results_by: ClassVar[tuple[str, ...]] = ("name", "pk")

    def get_queryset(self):
        if (
            not self.request.user.is_authenticated
            or not self.request.user.is_staff
            or self.model is None
        ):
            return self.model._default_manager.none()

        qs = self.model._default_manager.all()
        qs = self.filter_queryset(qs)
        qs = autocomplete_scope(qs, self.request)
        qs = self.get_search_results(qs, self.q)
        return qs.order_by(*self.order_results_by)

    def filter_queryset(self, qs: QuerySet) -> QuerySet:
        return qs


class RegionAutocompleteView(_StaffSelect2QuerySetView):
    model = Region
    search_fields = ("name",)


class ProvinceAutocompleteView(_StaffSelect2QuerySetView):
    model = Province
    search_fields = ("name", "region__name")

    def filter_queryset(self, qs):
        region_id = _forward_pk(self.forwarded, "region")
        if region_id:
            qs = qs.filter(region_id=region_id)
        return qs


class ColonyAutocompleteView(_StaffSelect2QuerySetView):
    model = Colony
    search_fields = ("name", "province__name")

    def filter_queryset(self, qs):
        province_id = _forward_pk(self.forwarded, "province")
        region_id = _forward_pk(self.forwarded, "region")
        if province_id:
            qs = qs.filter(province_id=province_id)
        elif region_id:
            qs = qs.filter(province__region_id=region_id)
        return qs


class ContractObjectAutocompleteView(_StaffSelect2QuerySetView):
    """`common.Object` — nomi `Object` bilan to‘qnashmasligi uchun."""

    model = Object
    search_fields = ("name", "colony__name", "object_type__name")

    def filter_queryset(self, qs):
        colony_id = _forward_pk(self.forwarded, "colony")
        province_id = _forward_pk(self.forwarded, "province")
        region_id = _forward_pk(self.forwarded, "region")
        if colony_id:
            qs = qs.filter(colony_id=colony_id)
        elif province_id:
            qs = qs.filter(colony__province_id=province_id)
        elif region_id:
            qs = qs.filter(colony__province__region_id=region_id)
        return qs
