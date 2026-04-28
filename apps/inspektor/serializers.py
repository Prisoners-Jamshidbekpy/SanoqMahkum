from django.contrib.auth import authenticate
from rest_framework import serializers

from .models import InspectorSessionRole
from .services import is_supported_inspector_user


class InspectorLoginSerializer(serializers.Serializer):
    phone = serializers.CharField()
    password = serializers.CharField(write_only=True)

    def validate(self, attrs):
        phone = attrs.get("phone")
        password = attrs.get("password")
        if not phone or not password:
            raise serializers.ValidationError("Telefon raqami va parol kiritilishi shart.")

        user = authenticate(request=self.context.get("request"), phone=phone, password=password)
        if not user:
            raise serializers.ValidationError("Noto'g'ri telefon raqami yoki parol.")
        if not user.is_active:
            raise serializers.ValidationError("Akkaunt faollashtirilmagan.")
        if not is_supported_inspector_user(user):
            raise serializers.ValidationError(
                "Sizga inspektor app bo'yicha kirish ruxsati berilmagan."
            )

        attrs["user"] = user
        return attrs


class InspectorRoleSelectionSerializer(serializers.Serializer):
    selected_role = serializers.ChoiceField(choices=InspectorSessionRole.choices)


class InspectorObjectSelectionSerializer(serializers.Serializer):
    selected_object_id = serializers.IntegerField(min_value=1)


class InspectorLogoutSerializer(serializers.Serializer):
    refresh = serializers.CharField(required=False, allow_blank=False)
