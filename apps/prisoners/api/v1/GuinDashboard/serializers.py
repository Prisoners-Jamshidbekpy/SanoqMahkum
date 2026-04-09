from rest_framework import serializers


class DashboardGenderCountSerializer(serializers.Serializer):
    male_count = serializers.IntegerField()
    female_count = serializers.IntegerField()
    male_prosentage = serializers.FloatField()
    female_prosentage = serializers.FloatField()
    total_count = serializers.IntegerField()


class DashboardStatusReferenceSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    name = serializers.CharField()


class DashboardStatusCountItemSerializer(serializers.Serializer):
    status = DashboardStatusReferenceSerializer(allow_null=True)
    male_count = serializers.IntegerField()
    female_count = serializers.IntegerField()
    total_count = serializers.IntegerField()


class DashboardStatusCountSerializer(serializers.Serializer):
    count = serializers.IntegerField()
    items = DashboardStatusCountItemSerializer(many=True)


class DashboardObjectTypeReferenceSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    name = serializers.CharField()


class DashboardObjectTypeCountItemSerializer(serializers.Serializer):
    object_type = DashboardObjectTypeReferenceSerializer(allow_null=True)
    male_count = serializers.IntegerField()
    female_count = serializers.IntegerField()
    total_count = serializers.IntegerField()


class DashboardObjectTypeCountSerializer(serializers.Serializer):
    count = serializers.IntegerField()
    items = DashboardObjectTypeCountItemSerializer(many=True)


class DashboardDiseaseReferenceSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    name = serializers.CharField()


class DashboardDiseaseCountItemSerializer(serializers.Serializer):
    disease = DashboardDiseaseReferenceSerializer(allow_null=True)
    male_count = serializers.IntegerField()
    female_count = serializers.IntegerField()
    total_count = serializers.IntegerField()


class DashboardDiseaseCountSerializer(serializers.Serializer):
    count = serializers.IntegerField()
    items = DashboardDiseaseCountItemSerializer(many=True)


class DashboardDisabilityReferenceSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    name = serializers.CharField()


class DashboardDisabilityCountItemSerializer(serializers.Serializer):
    disability = DashboardDisabilityReferenceSerializer(allow_null=True)
    male_count = serializers.IntegerField()
    female_count = serializers.IntegerField()
    total_count = serializers.IntegerField()


class DashboardDisabilityCountSerializer(serializers.Serializer):
    count = serializers.IntegerField()
    items = DashboardDisabilityCountItemSerializer(many=True)
