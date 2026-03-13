from django.contrib.auth import authenticate, get_user_model
from rest_framework import serializers

User = get_user_model()


class PhoneLoginSerializer(serializers.Serializer):
    phone = serializers.CharField()
    password = serializers.CharField(write_only=True)

    def validate(self, attrs):
        phone = attrs.get("phone")
        password = attrs.get("password")

        if phone and password:
            user = authenticate(request=self.context.get("request"), phone=phone, password=password)
            if not user:
                raise serializers.ValidationError("❌ Noto‘g‘ri telefon raqami yoki parol")
            if not user.is_active:
                raise serializers.ValidationError("❌ Akkaunt faollashtirilmagan")
        else:
            raise serializers.ValidationError("❌ Telefon raqami va parol kiritilishi shart")

        attrs["user"] = user
        return attrs
