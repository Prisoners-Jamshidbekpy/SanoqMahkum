from rest_framework import serializers


class RefreshTokenSerializer(serializers.Serializer):
    refresh = serializers.CharField(
        help_text="Login paytida olingan JWT refresh token",
    )
