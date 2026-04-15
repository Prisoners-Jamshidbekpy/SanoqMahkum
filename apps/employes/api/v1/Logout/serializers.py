from rest_framework import serializers


class LogoutSerializer(serializers.Serializer):
    refresh = serializers.CharField(
        help_text="Blacklist'ga tushishi kerak bo'lgan JWT refresh token",
    )
