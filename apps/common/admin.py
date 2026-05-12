# common/admin.py

from django.contrib import admin
from django.utils.html import format_html
from django.utils.translation import gettext_lazy as _

from apps.employes.admin_role_scope import RoleScopedAdminMixin
from apps.prisoners.models import ObjectTypePrisonerStatus, Prisoner, PrisonerStatus

from .models import Colony, Object, ObjectType, Province, Region

# ═══════════════════════════════════════════════════════
#  INLINE CLASSES
# ═══════════════════════════════════════════════════════


class ProvinceInline(RoleScopedAdminMixin, admin.TabularInline):
    model = Province
    extra = 1
    fields = ("name", "unique_id")
    verbose_name = _("Viloyat")
    verbose_name_plural = _("Viloyatlar")


class ColonyInline(RoleScopedAdminMixin, admin.TabularInline):
    model = Colony
    extra = 1
    fields = ("name", "unique_id")
    verbose_name = _("Koloniya")
    verbose_name_plural = _("Koloniyalar")


class ObjectInline(RoleScopedAdminMixin, admin.TabularInline):
    model = Object
    extra = 1
    fields = ("name", "object_type", "capacity", "unique_id")
    verbose_name = _("Obyekt")
    verbose_name_plural = _("Obyektlar")
    autocomplete_fields = ("object_type",)


class ObjectTypePrisonerStatusInline(RoleScopedAdminMixin, admin.TabularInline):
    """
    ObjectType sahifasida — u bilan bog'liq PrisonerStatus'larni ko'rsatadi.
    """

    model = ObjectTypePrisonerStatus
    extra = 1
    fields = ("prisoner_status",)
    verbose_name = _("Bog'liq mahkum statusi")
    verbose_name_plural = _("Bog'liq mahkum statuslari")
    autocomplete_fields = ("prisoner_status",)


class PrisonerInline(RoleScopedAdminMixin, admin.TabularInline):
    """
    PrisonerStatus sahifasida — shu statusga ega mahkumlarni ko'rsatadi.
    """

    model = Prisoner
    extra = 0  # bo'sh qator kerak emas — faqat mavjudlarni ko'rish
    can_delete = False  # bu yerdan o'chirmaslik uchun
    show_change_link = True  # mahkum sahifasiga o'tish uchun havola
    verbose_name = _("Mahkum")
    verbose_name_plural = _("Bu statusdagi mahkumlar")

    # Faqat ma'lumotli ustunlar — inline'ni yengil saqlash uchun
    fields = ("full_name", "colony", "danger_level", "date_of_sentencing")
    readonly_fields = ("full_name", "colony", "danger_level", "date_of_sentencing")


# ═══════════════════════════════════════════════════════
#  REGION
# ═══════════════════════════════════════════════════════


@admin.register(Region)
class RegionAdmin(RoleScopedAdminMixin, admin.ModelAdmin):
    list_display = ("name", "unique_id", "get_provinces_count", "get_provinces_names")
    search_fields = ("name", "unique_id")
    inlines = (ProvinceInline,)
    ordering = ("id",)

    @admin.display(description=_("Viloyatlar soni"))
    def get_provinces_count(self, obj):
        count = obj.provinces.count()
        return format_html('<span style="font-weight:600;color:#1D9E75">{}</span>', count)

    @admin.display(description=_("Viloyatlar"))
    def get_provinces_names(self, obj):
        names = obj.provinces.values_list("name", flat=True)
        return ", ".join(names) if names else "—"


# ═══════════════════════════════════════════════════════
#  PROVINCE
# ═══════════════════════════════════════════════════════


@admin.register(Province)
class ProvinceAdmin(RoleScopedAdminMixin, admin.ModelAdmin):
    list_display = ("name", "region", "unique_id", "get_colonies_count", "get_colonies_names")
    search_fields = ("name", "region__name", "unique_id")
    list_filter = ("region",)
    inlines = (ColonyInline,)
    ordering = ("id",)

    @admin.display(description=_("Koloniyalar soni"))
    def get_colonies_count(self, obj):
        count = obj.colonies.count()
        return format_html('<span style="font-weight:600;color:#1D9E75">{}</span>', count)

    @admin.display(description=_("Koloniyalar"))
    def get_colonies_names(self, obj):
        names = obj.colonies.values_list("name", flat=True)
        return ", ".join(names) if names else "—"


# ═══════════════════════════════════════════════════════
#  COLONY
# ═══════════════════════════════════════════════════════


@admin.register(Colony)
class ColonyAdmin(RoleScopedAdminMixin, admin.ModelAdmin):
    list_display = ("name", "province", "unique_id", "get_objects_count", "get_total_capacity")
    search_fields = ("name", "province__name", "unique_id")
    list_filter = ("province__region", "province")
    inlines = (ObjectInline,)
    ordering = ("id",)

    @admin.display(description=_("Obyektlar soni"))
    def get_objects_count(self, obj):
        count = obj.objects.count()
        return format_html('<span style="font-weight:600;color:#1D9E75">{}</span>', count)

    @admin.display(description=_("Umumiy sig'im"))
    def get_total_capacity(self, obj):
        from django.db.models import Sum

        total = obj.objects.aggregate(total=Sum("capacity"))["total"] or 0
        return format_html('<span style="color:#534AB7;font-weight:600">{}</span>', total)


# ═══════════════════════════════════════════════════════
#  OBJECT TYPE
# ═══════════════════════════════════════════════════════


@admin.register(ObjectType)
class ObjectTypeAdmin(RoleScopedAdminMixin, admin.ModelAdmin):
    list_display = ("name", "objects_count", "get_linked_statuses")
    search_fields = ("name",)  # autocomplete uchun SHART
    inlines = (ObjectTypePrisonerStatusInline,)

    @admin.display(description=_("Bog'liq mahkum statuslari"))
    def get_linked_statuses(self, obj):
        names = obj.prisoner_statuses.values_list("name", flat=True)
        if not names:
            return format_html('<span style="color:#aaa">—</span>')
        badges = "".join(
            f'<span style="display:inline-block;margin:1px 3px;padding:2px 8px;'
            f'border-radius:10px;font-size:11px;background:#EEEDFE;color:#3C3489">'
            f"{name}</span>"
            for name in names
        )
        return format_html(badges)


# ═══════════════════════════════════════════════════════
#  OBJECT
# ═══════════════════════════════════════════════════════


@admin.register(Object)
class ObjectAdmin(RoleScopedAdminMixin, admin.ModelAdmin):
    list_display = ("name", "object_type", "colony", "unique_id", "capacity")
    search_fields = ("name", "colony__name", "unique_id")
    list_filter = ("object_type", "colony__province__region")
    autocomplete_fields = ("colony", "object_type")
    ordering = ("id",)


# ═══════════════════════════════════════════════════════
#  PRISONER STATUS  (prisoners app'dan import, shu faylda ro'yxatdan o'tkazish)
# ═══════════════════════════════════════════════════════


class PrisonerStatusObjectTypeInline(RoleScopedAdminMixin, admin.TabularInline):
    """
    PrisonerStatus sahifasida — u bilan bog'liq ObjectType'larni ko'rsatadi.
    """

    model = ObjectTypePrisonerStatus
    extra = 1
    fields = ("object_type",)
    verbose_name = _("Bog'liq obyekt turi")
    verbose_name_plural = _("Bog'liq obyekt turlari")
    autocomplete_fields = ("object_type",)


@admin.register(PrisonerStatus)
class PrisonerStatusAdmin(RoleScopedAdminMixin, admin.ModelAdmin):
    list_display = ("name", "get_object_types", "get_prisoners_count", "additional_info_short")
    search_fields = ("name",)  # autocomplete uchun SHART
    inlines = (PrisonerStatusObjectTypeInline, PrisonerInline)

    @admin.display(description=_("Bog'liq obyekt turlari"))
    def get_object_types(self, obj):
        names = obj.object_types.values_list("name", flat=True)
        if not names:
            return format_html('<span style="color:#aaa">—</span>')
        badges = "".join(
            f'<span style="display:inline-block;margin:1px 3px;padding:2px 8px;'
            f'border-radius:10px;font-size:11px;background:#E1F5EE;color:#085041">'
            f"{name}</span>"
            for name in names
        )
        return format_html(badges)

    @admin.display(description=_("Mahkumlar soni"))
    def get_prisoners_count(self, obj):
        count = obj.prisoner_set.count()
        return format_html('<span style="font-weight:600;color:#D85A30">{}</span>', count)

    @admin.display(description=_("Qo'shimcha ma'lumot"))
    def additional_info_short(self, obj):
        if obj.additional_info:
            text = obj.additional_info
            return text[:70] + "…" if len(text) > 70 else text
        return "—"


# ═══════════════════════════════════════════════════════
#  THROUGH MODEL  (bevosita boshqarish uchun ixtiyoriy)
# ═══════════════════════════════════════════════════════


@admin.register(ObjectTypePrisonerStatus)
class ObjectTypePrisonerStatusAdmin(RoleScopedAdminMixin, admin.ModelAdmin):
    list_display = ("prisoner_status", "object_type")
    list_filter = ("object_type",)
    search_fields = ("prisoner_status__name", "object_type__name")
    autocomplete_fields = ("prisoner_status", "object_type")
