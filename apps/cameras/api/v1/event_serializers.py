from __future__ import annotations

from rest_framework import serializers

from apps.cameras.models import HumanDetectionEvent


class HumanDetectionEventListSerializer(serializers.ModelSerializer):
    image_url = serializers.SerializerMethodField()
    camera = serializers.SerializerMethodField()

    class Meta:
        model = HumanDetectionEvent
        fields = (
            "id",
            "name",
            "description",
            "timestamp",
            "event_type",
            "is_simulated",
            "is_read",
            "notified_at",
            "created_at",
            "updated_at",
            "image_url",
            "camera",
        )

    def get_image_url(self, obj: HumanDetectionEvent):
        request = self.context.get("request")
        if obj.image and request:
            return request.build_absolute_uri(obj.image.url)
        return None

    def get_camera(self, obj: HumanDetectionEvent):
        if not obj.camera_device_id:
            return None
        c = obj.camera_device
        return {
            "id": c.id,
            "name": c.name,
            "ipv4_address": str(c.ipv4_address),
            "object_id": c.object_id,
        }
