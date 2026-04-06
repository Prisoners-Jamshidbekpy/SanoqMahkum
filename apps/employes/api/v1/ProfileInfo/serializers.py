from rest_framework import serializers

from apps.employes.models import Employe
from apps.prisoners.api.v1.GUINDash.services import get_translated_attr


class ProfileInfoSerializer(serializers.ModelSerializer):
    role_label = serializers.CharField(source="get_role_display", read_only=True)
    title_label = serializers.CharField(source="get_title_display", read_only=True)
    region = serializers.SerializerMethodField()
    province = serializers.SerializerMethodField()
    colony = serializers.SerializerMethodField()
    object = serializers.SerializerMethodField()

    class Meta:
        model = Employe
        fields = (
            "id",
            "phone",
            "full_name",
            "first_name",
            "last_name",
            "father_name",
            "gender",
            "birth_date",
            "citizenship",
            "pinfl",
            "passport_id",
            "birthplace",
            "nationality",
            "photo",
            "permanent_residence",
            "register_add",
            "last_add",
            "family_info",
            "emergency_contact_person",
            "role",
            "role_label",
            "division",
            "position",
            "title",
            "title_label",
            "region",
            "province",
            "colony",
            "object",
            "extra_data",
            "is_active",
            "is_staff",
            "is_superuser",
            "last_login",
            "date_joined",
            "created_at",
            "updated_at",
        )

    def get_region(self, obj: Employe):
        return self._build_named_reference(obj.region)

    def get_province(self, obj: Employe):
        return self._build_named_reference(obj.province)

    def get_colony(self, obj: Employe):
        return self._build_named_reference(obj.colony)

    def get_object(self, obj: Employe):
        return self._build_named_reference(obj.object)

    def _build_named_reference(self, instance):
        if instance is None:
            return None
        return {
            "id": instance.id,
            "unique_id": instance.unique_id,
            "name": get_translated_attr(instance, "name"),
        }
