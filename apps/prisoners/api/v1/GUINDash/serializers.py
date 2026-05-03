from rest_framework import serializers

from apps.prisoners.api.v1.GUINDash.services import get_translated_attr
from apps.prisoners.models import Prisoner


class PrisonerListSerializer(serializers.ModelSerializer):
    gender_label = serializers.CharField(source="get_gender_display", read_only=True)
    danger_level_label = serializers.CharField(source="get_danger_level_display", read_only=True)
    smena_label = serializers.CharField(source="get_smena_display", read_only=True)
    disability = serializers.SerializerMethodField()
    region = serializers.SerializerMethodField()
    province = serializers.SerializerMethodField()
    colony = serializers.SerializerMethodField()
    place_object = serializers.SerializerMethodField()
    status = serializers.SerializerMethodField()
    propensities = serializers.SerializerMethodField()
    sentence_end_date = serializers.DateField(source="exp_date_of_sentence", read_only=True)

    class Meta:
        model = Prisoner
        fields = (
            "id",
            "created_at",
            "updated_at",
            "first_name",
            "last_name",
            "father_name",
            "full_name",
            "gender",
            "gender_label",
            "birth_date",
            "citizenship",
            "pinfl",
            "passport_id",
            "birthplace",
            "nationality",
            "photo",
            "faceid",
            "fingerprint",
            "permanent_residence",
            "register_add",
            "last_add",
            "phone",
            "family_info",
            "emergency_contact_person",
            "date_of_sentencing",
            "sentence_end_date",
            "escape_attempts",
            "danger_level",
            "danger_level_label",
            "smena",
            "smena_label",
            "psychological_evaluation",
            "active_prisoner",
            "disability",
            "region",
            "province",
            "colony",
            "place_object",
            "status",
            "propensities",
        )

    def get_disability(self, obj: Prisoner):
        if obj.disability is None:
            return None
        return {
            "id": obj.disability.id,
            "name": get_translated_attr(obj.disability, "type_name"),
        }

    def get_region(self, obj: Prisoner):
        return self._build_named_reference(obj.region)

    def get_province(self, obj: Prisoner):
        return self._build_named_reference(obj.province)

    def get_colony(self, obj: Prisoner):
        return self._build_named_reference(obj.colony)

    def get_place_object(self, obj: Prisoner):
        if obj.place_object is None:
            return None
        return {
            "id": obj.place_object.id,
            "unique_id": obj.place_object.unique_id,
            "name": get_translated_attr(obj.place_object, "name"),
            "object_type": self._build_named_reference(
                obj.place_object.object_type,
                include_unique_id=False,
            ),
        }

    def get_status(self, obj: Prisoner):
        return self._build_named_reference(obj.status, include_unique_id=False)

    def get_propensities(self, obj: Prisoner):
        return [
            {
                "id": item.id,
                "name": get_translated_attr(item, "name"),
                "degree": item.degree,
                "description": item.description or "",
            }
            for item in obj.propensities.all()
        ]

    def _build_named_reference(self, instance, *, include_unique_id: bool = True):
        if instance is None:
            return None

        data = {
            "id": instance.id,
            "name": get_translated_attr(instance, "name"),
        }
        if include_unique_id and hasattr(instance, "unique_id"):
            data["unique_id"] = instance.unique_id
        return data


__all__ = ["PrisonerListSerializer"]
