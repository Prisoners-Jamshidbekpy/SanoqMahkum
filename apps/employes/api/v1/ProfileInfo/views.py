from typing import ClassVar

from drf_yasg.utils import swagger_auto_schema
from rest_framework import generics
from rest_framework.permissions import IsAuthenticated

from .serializers import ProfileInfoSerializer


class ProfileInfoAPIView(generics.RetrieveAPIView):
    permission_classes: ClassVar = [IsAuthenticated]
    serializer_class = ProfileInfoSerializer

    @swagger_auto_schema(
        operation_summary="Current user profile",
        operation_description="Tizimga kirgan foydalanuvchining profil ma'lumotlarini qaytaradi.",
        tags=["Authentication"],
    )
    def get(self, request, *args, **kwargs):
        return self.retrieve(request, *args, **kwargs)

    def get_object(self):
        return self.request.user


__all__ = ["ProfileInfoAPIView"]
