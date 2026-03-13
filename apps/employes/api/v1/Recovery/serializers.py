from django.contrib.auth import get_user_model
from rest_framework import serializers

User = get_user_model()


class RecoverySerializer(serializers.Serializer):
    phone = serializers.CharField()

    def validate_phone(self, value):
        if not User.objects.filter(phone=value).exists():
            raise serializers.ValidationError("User with this phone number does not exist.")
        return value
