from django.contrib import admin

from .models import Colony, Object, Object_Type, Province, Region


# ---------- Inline classes ----------
class ProvinceInline(admin.TabularInline):
    model = Province
    extra = 0


class ColonyInline(admin.TabularInline):
    model = Colony
    extra = 0


class Object_Inline(admin.TabularInline):
    model = Object
    extra = 0


@admin.register(Region)
class RegionAdmin(admin.ModelAdmin):
    list_display = ("name", "get_provinces_names", "unique_id")
    search_fields = ("name", "unique_id")
    inlines = (ProvinceInline,)

    def get_provinces_names(self, obj):
        return ", ".join(province.name for province in obj.provinces.all())

    get_provinces_names.short_description = "Viloyatlar"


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


@admin.register(Object_Type)
class Object_TypeAdmin(admin.ModelAdmin):
    list_display = ("name", "objects_count")
    search_fields = ("name",)


@admin.register(Object)
class ObjectAdmin(admin.ModelAdmin):
    list_display = ("name", "colony", "unique_id", "capacity")
    search_fields = ("name", "colony__name", "unique_id")
