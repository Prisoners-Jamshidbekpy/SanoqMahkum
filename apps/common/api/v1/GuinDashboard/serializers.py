from rest_framework import serializers


class CommonReferenceSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    name = serializers.CharField()
    unique_id = serializers.IntegerField(required=False, allow_null=True)
    guin = serializers.CharField(required=False)
    region_id = serializers.IntegerField(required=False)
    province_id = serializers.IntegerField(required=False)
    colony_id = serializers.IntegerField(required=False)
    capacity = serializers.IntegerField(required=False)
    object_type = serializers.DictField(required=False)


class RegionDetailSerializer(CommonReferenceSerializer):
    addition_info = serializers.CharField(allow_null=True, required=False)
    provinces = CommonReferenceSerializer(many=True)


class ProvinceDetailSerializer(CommonReferenceSerializer):
    addition_info = serializers.CharField(allow_null=True, required=False)
    region = CommonReferenceSerializer()
    colonies = CommonReferenceSerializer(many=True)


class ColonyDetailSerializer(CommonReferenceSerializer):
    addition_info = serializers.CharField(allow_null=True, required=False)
    province = CommonReferenceSerializer()
    objects = CommonReferenceSerializer(many=True)


class ObjectTypeDetailSerializer(CommonReferenceSerializer):
    addition_info = serializers.CharField(allow_null=True, required=False)
    objects = CommonReferenceSerializer(many=True)


class ObjectDetailSerializer(CommonReferenceSerializer):
    addition_info = serializers.CharField(allow_null=True, required=False)
    colony = CommonReferenceSerializer()
    object_type = CommonReferenceSerializer()
