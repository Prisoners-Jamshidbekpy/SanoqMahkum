from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.employes.utils import generate_recovery_code

from .serializers import RecoverySerializer

User = get_user_model()


class RecoveryAPIView(APIView):
    permission_classes = ()
    serializer_class = RecoverySerializer

    def post(self, request, *args, **kwargs):
        serializer = self.serializer_class(data=request.data)
        if serializer.is_valid():
            phone = serializer.validated_data["phone"]
            try:
                User.objects.get(phone=phone)
                generate_recovery_code()
                # Here you would typically send the recovery code to the user's phone number
                # For example, using an SMS gateway service
                # send_sms(phone, f"Your recovery code is: {recovery_code}")
                return Response(
                    {"message": "Recovery code sent to your phone."}, status=status.HTTP_200_OK
                )
            except User.DoesNotExist:
                return Response(
                    {"error": "User with this phone number does not exist."},
                    status=status.HTTP_404_NOT_FOUND,
                )
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
