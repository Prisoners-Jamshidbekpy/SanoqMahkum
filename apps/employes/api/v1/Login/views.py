from drf_yasg import openapi
from drf_yasg.utils import swagger_auto_schema
from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework_simplejwt.tokens import RefreshToken

from .serializers import PhoneLoginSerializer

login_response_schema = openapi.Schema(
    type=openapi.TYPE_OBJECT,
    required=["refresh", "access"],
    properties={
        "refresh": openapi.Schema(
            type=openapi.TYPE_STRING,
            description="JWT refresh token",
        ),
        "access": openapi.Schema(
            type=openapi.TYPE_STRING,
            description=(
                "JWT access token. Swagger `Authorize` oynasiga `Bearer <access>` qilib kiriting."
            ),
        ),
    },
)


class PhoneLoginAPIView(generics.GenericAPIView):
    serializer_class = PhoneLoginSerializer
    permission_classes = ()

    @swagger_auto_schema(
        operation_summary="JWT login",
        operation_description=(
            "Telefon raqami va parol orqali tizimga kiradi va JWT tokenlar qaytaradi. "
            "Swagger ichida himoyalangan endpointlarni test qilish uchun `access` tokenni "
            "`Bearer <access_token>` formatida `Authorize` ga kiriting."
        ),
        request_body=PhoneLoginSerializer,
        responses={200: login_response_schema},
        security=[],
        tags=["Authentication"],
    )
    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.validated_data.get("user")

        refresh = RefreshToken.for_user(user)

        return Response(
            {
                "refresh": str(refresh),
                "access": str(refresh.access_token),
            },
            status=status.HTTP_200_OK,
        )


__all__ = ["PhoneLoginAPIView"]
