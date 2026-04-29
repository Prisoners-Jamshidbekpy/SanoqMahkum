from rest_framework import serializers


class AttendanceCameraCompareRequestSerializer(serializers.Serializer):
    prisoner_id = serializers.CharField(
        help_text="Mobil tomonidan yuboriladigan prisoner identifikatori."
    )
    images = serializers.ListField(
        child=serializers.CharField(),
        min_length=3,
        help_text="Kamida 3 ta front image URL yuboriladi. Tizim birinchi 3 tasini ishlatadi.",
    )
