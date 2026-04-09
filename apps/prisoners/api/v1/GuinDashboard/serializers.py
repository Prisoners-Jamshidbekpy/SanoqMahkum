# from rest_framework import serializers

# from apps.prisoners.models import Prisoner

# class DashboardGenderSerializer(serializers.ModelSerializer):


#     class Meta:
#         model = Prisoner
#         fields = ("id", "male_count", "female_count", "total_count")


#     def get_male_count(self, obj):
#         return Prisoner.objects.filter(gender=Prisoner.gender.MALE).count()

#     def get_female_count(self, obj):
#         return Prisoner.objects.filter(gender=Prisoner.gender.FEMALE).count()

#     def get_total_count(self, obj):
#         return Prisoner.objects.filter(active_prisoner=True).count()
