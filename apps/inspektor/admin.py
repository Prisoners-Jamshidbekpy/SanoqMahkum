from django.contrib import admin

from .models import InspectorSession


@admin.register(InspectorSession)
class InspectorSessionAdmin(admin.ModelAdmin):
    list_display = ("user", "selected_role", "selected_object", "updated_at")
    list_select_related = ("user", "selected_object")
    search_fields = ("user__full_name", "user__phone")
