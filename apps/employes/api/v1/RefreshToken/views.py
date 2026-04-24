from drf_yasg import openapi
from drf_yasg.utils import swagger_auto_schema
from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework_simplejwt.exceptions import InvalidToken, TokenError
from rest_framework_simplejwt.tokens import RefreshToken

from .serializers import RefreshTokenSerializer

refresh_response_schema = openapi.Schema(
    type=openapi.TYPE_OBJECT,
    required=["access"],
    properties={
        "access": openapi.Schema(
            type=openapi.TYPE_STRING,
            description="Yangi JWT access token",
        ),
        "refresh": openapi.Schema(
            type=openapi.TYPE_STRING,
            description=(
                "Yangi JWT refresh token (faqat ROTATE_REFRESH_TOKENS=True bo'lsa qaytadi)"
            ),
        ),
    },
)


class RefreshTokenAPIView(generics.GenericAPIView):
    serializer_class = RefreshTokenSerializer
    permission_classes = ()

    @swagger_auto_schema(
        operation_summary="JWT refresh",
        operation_description=(
            "Mavjud refresh token orqali yangi access token oladi. "
            "Agar `ROTATE_REFRESH_TOKENS` yoqilgan bo'lsa, yangi refresh token ham qaytadi."
        ),
        request_body=RefreshTokenSerializer,
        responses={
            200: refresh_response_schema,
            401: openapi.Schema(
                type=openapi.TYPE_OBJECT,
                properties={
                    "detail": openapi.Schema(type=openapi.TYPE_STRING),
                    "code": openapi.Schema(type=openapi.TYPE_STRING),
                },
            ),
        },
        security=[],
        tags=["Authentication"],
    )
    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            refresh = RefreshToken(serializer.validated_data["refresh"])
        except TokenError as e:
            raise InvalidToken(e.args[0]) from e

        data = {"access": str(refresh.access_token)}

        from django.conf import settings

        if getattr(settings, "SIMPLE_JWT", {}).get("ROTATE_REFRESH_TOKENS", False):
            refresh.set_jti()
            refresh.set_exp()
            data["refresh"] = str(refresh)

        return Response(data, status=status.HTTP_200_OK)


__all__ = ["RefreshTokenAPIView"]
