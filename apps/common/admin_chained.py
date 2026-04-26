from __future__ import annotations

from django.http import JsonResponse
from django.urls import path, reverse

from apps.common.models import Colony, Object, Province


class ChainedLocationAdminMixin:
    change_form_template = "admin/common/chained_change_form.html"

    @staticmethod
    def _build_option_items(queryset):
        return [{"id": item.pk, "label": str(item)} for item in queryset]

    def get_urls(self):
        urls = super().get_urls()
        custom_urls = [
            path(
                "load-provinces/",
                self.admin_site.admin_view(self.load_provinces_view),
                name=f"{self.model._meta.app_label}_{self.model._meta.model_name}_load_provinces",
            ),
            path(
                "load-colonies/",
                self.admin_site.admin_view(self.load_colonies_view),
                name=f"{self.model._meta.app_label}_{self.model._meta.model_name}_load_colonies",
            ),
            path(
                "load-objects/",
                self.admin_site.admin_view(self.load_objects_view),
                name=f"{self.model._meta.app_label}_{self.model._meta.model_name}_load_objects",
            ),
        ]
        return custom_urls + urls

    def load_provinces_view(self, request):
        region_id = request.GET.get("region")
        queryset = Province._default_manager.none()
        if region_id:
            queryset = Province._default_manager.filter(region_id=region_id).order_by("id")
        return JsonResponse({"results": self._build_option_items(queryset)})

    def load_colonies_view(self, request):
        province_id = request.GET.get("province")
        region_id = request.GET.get("region")
        queryset = Colony._default_manager.none()
        if province_id:
            queryset = Colony._default_manager.filter(province_id=province_id).order_by("id")
        elif region_id:
            queryset = Colony._default_manager.filter(province__region_id=region_id).order_by("id")
        return JsonResponse({"results": self._build_option_items(queryset)})

    def load_objects_view(self, request):
        colony_id = request.GET.get("colony")
        queryset = Object._default_manager.none()
        if colony_id:
            queryset = Object._default_manager.filter(colony_id=colony_id).order_by("id")
        return JsonResponse({"results": self._build_option_items(queryset)})

    def get_chained_url_map(self, base_form):
        fields = base_form.base_fields
        url_map = {}

        if "province" in fields and "region" in fields:
            url_map["province"] = {
                "parent": "region",
                "url": reverse(
                    f"admin:{self.model._meta.app_label}_{self.model._meta.model_name}_load_provinces"
                ),
            }

        if "colony" in fields:
            parent = "province" if "province" in fields else "region"
            url_map["colony"] = {
                "parent": parent,
                "url": reverse(
                    f"admin:{self.model._meta.app_label}_{self.model._meta.model_name}_load_colonies"
                ),
            }

        object_field_name = None
        if "object" in fields:
            object_field_name = "object"
        elif "place_object" in fields:
            object_field_name = "place_object"

        if object_field_name is not None and "colony" in fields:
            url_map[object_field_name] = {
                "parent": "colony",
                "url": reverse(
                    f"admin:{self.model._meta.app_label}_{self.model._meta.model_name}_load_objects"
                ),
            }

        return url_map

    def get_form(self, request, obj=None, change=False, **kwargs):
        base_form = super().get_form(request, obj, change=change, **kwargs)
        chained_url_map = self.get_chained_url_map(base_form)

        class BoundChainedAdminForm(base_form):
            _chained_url_map = chained_url_map

        return BoundChainedAdminForm
