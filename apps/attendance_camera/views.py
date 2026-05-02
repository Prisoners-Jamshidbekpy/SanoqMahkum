from typing import ClassVar

from drf_yasg import openapi
from drf_yasg.utils import swagger_auto_schema
from rest_framework import status
from rest_framework.parsers import JSONParser
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.prisoners.models import Prisoner

from .compare_engine import CompareEngineError
from .serializers import AttendanceCameraCompareRequestSerializer
from .services import build_compare_payload, mark_prisoner_present_via_mobile, send_compare_request

COMPARE_RESPONSE_SCHEMA = openapi.Schema(
    type=openapi.TYPE_OBJECT,
    required=["user_id", "matched"],
    properties={
        "user_id": openapi.Schema(type=openapi.TYPE_STRING),
        "matched": openapi.Schema(type=openapi.TYPE_BOOLEAN),
    },
)


class AttendanceCameraCompareAPIView(APIView):
    permission_classes: ClassVar = [AllowAny]
    parser_classes: ClassVar = [JSONParser]

    @swagger_auto_schema(
        operation_summary="Mobil compare orqali attendance belgilash",
        operation_description=(
            "Swagger uchun qulay `prisoner_id` + `images` formatini qabul qiladi. "
            "Eski `{<prisoner_id>: [images...]}` payload ham backward compatibility uchun ishlaydi."
        ),
        request_body=AttendanceCameraCompareRequestSerializer,
        responses={
            200: COMPARE_RESPONSE_SCHEMA,
            400: openapi.Schema(
                type=openapi.TYPE_OBJECT,
                properties={"detail": openapi.Schema(type=openapi.TYPE_STRING)},
            ),
        },
        security=[],
        tags=["Attendance Camera"],
    )
    def post(self, request, *args, **kwargs):
        prisoner_id, images, error_message = self._extract_request_data(request.data)
        if error_message:
            return Response(
                {"detail": error_message},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if not isinstance(images, list) or len(images) < 3:
            return Response(
                {"detail": "Siz kamida 3 ta rasm yuboring."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        result = self._process_prisoner_compare(
            prisoner_id=str(prisoner_id),
            images=images[:3],
            build_absolute_uri=request.build_absolute_uri,
        )
        return Response(result, status=status.HTTP_200_OK)

    def _extract_request_data(self, data):
        if not isinstance(data, dict) or not data:
            return (
                None,
                None,
                (
                    "Payload `prisoner_id` va `images` ko'rinishida bo'lishi kerak "
                    "yoki eski `{prisoner_id: [images...]}` formatida yuborilishi kerak."
                ),
            )

        if "prisoner_id" in data and "images" in data:
            serializer = AttendanceCameraCompareRequestSerializer(data=data)
            serializer.is_valid(raise_exception=True)
            validated_data = serializer.validated_data
            return str(validated_data["prisoner_id"]), validated_data["images"], None

        if len(data) != 1:
            return None, None, "Payload ichida faqat bitta prisoner_id bo'lishi kerak."

        prisoner_id, images = next(iter(data.items()))
        return str(prisoner_id), images, None

    def _process_prisoner_compare(self, *, prisoner_id: str, images, build_absolute_uri):
        """Yuz solishtirish natijasini qaytaradi: faqat haqiqiy mos kelganda `matched: True`."""
        failure = {"user_id": str(prisoner_id), "matched": False}
        if not isinstance(images, list) or not images:
            return failure

        prisoner = Prisoner.objects.filter(pk=prisoner_id).first()
        if prisoner is None:
            return failure

        compare_payload = build_compare_payload(
            prisoner,
            [str(image) for image in images],
            build_absolute_uri,
        )
        if not compare_payload["back_image"]:
            return failure

        try:
            compare_response = send_compare_request(compare_payload)
        except (CompareEngineError, ValueError):
            return failure

        if bool(compare_response.get("matched")):
            mark_prisoner_present_via_mobile(prisoner)
            return {"user_id": str(prisoner_id), "matched": True}
        return failure
