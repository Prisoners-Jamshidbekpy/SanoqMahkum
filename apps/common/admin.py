from django.contrib import admin
from django.utils.translation import gettext_lazy as _

from apps.prisoners.models import ObjectTypePrisonerStatus

from .models import Colony, Object, ObjectType, Province, Region


# ---------- Inline classes ----------
class ProvinceInline(admin.TabularInline):
    model = Province
    extra = 1


class ColonyInline(admin.TabularInline):
    model = Colony
    extra = 1


class Object_Inline(admin.TabularInline):
    model = Object
    extra = 1


class ObjectTypePrisonerStatusInline(admin.TabularInline):
    model = ObjectTypePrisonerStatus
    extra = 1


@admin.register(Region)
class RegionAdmin(admin.ModelAdmin):
    list_display = ("name", "get_provinces_names", "unique_id")
    search_fields = ("name", "unique_id")
    inlines = (ProvinceInline,)

    def get_provinces_names(self, obj):
        return ", ".join(province.name for province in obj.provinces.all())

    get_provinces_names.short_description = _("Viloyatlar")


@admin.register(Province)
class ProvinceAdmin(admin.ModelAdmin):
    list_display = ("name", "region", "unique_id")
    search_fields = ("name", "region__name", "unique_id")
    inlines = (ColonyInline,)


@admin.register(Colony)
class ColonyAdmin(admin.ModelAdmin):
    list_display = ("name", "province", "unique_id")
    search_fields = ("name", "province__name", "unique_id")
    inlines = (Object_Inline,)


@admin.register(ObjectType)
class ObjectTypeAdmin(admin.ModelAdmin):
    list_display = ("name", "objects_count")
    search_fields = ("name",)
    inlines = (ObjectTypePrisonerStatusInline,)


@admin.register(Object)
class ObjectAdmin(admin.ModelAdmin):
    list_display = ("name", "colony", "unique_id", "capacity")
    search_fields = ("name", "colony__name", "unique_id")
