import base64
from typing import ClassVar

from drf_yasg import openapi
from drf_yasg.utils import swagger_auto_schema
from rest_framework import status
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.prisoners.models import Prisoner

from .compare_engine import MAX_IMAGE_BYTES, CompareEngineError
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

ATTENDANCE_CAMERA_COMPARE_JSON_BODY = openapi.Schema(
    type=openapi.TYPE_OBJECT,
    required=["prisoner_id", "images"],
    properties={
        "prisoner_id": openapi.Schema(
            type=openapi.TYPE_STRING,
            description=(
                "Mahkum yozuvining birlamchi kaliti (`Prisoner.pk`, odatda UUID). "
                "Swaggerda sinash uchun DBdagi haqiqiy kalitni qo'ying."
            ),
        ),
        "images": openapi.Schema(
            type=openapi.TYPE_ARRAY,
            items=openapi.Schema(
                type=openapi.TYPE_STRING,
                description=(
                    "Har biri: ochiq **https://** rasm manzili "
                    "yoki mobil uchun `data:image/jpeg;base64,<BASE64>` data URL."
                ),
            ),
            min_items=3,
            description=(
                "Kamida 3 ta front (old tomondan) surat. "
                "Tizim faqat dastlabki 3 tasini solishtirishga oladi."
            ),
        ),
    },
    example={
        "prisoner_id": "3fa85f64-5717-4562-b3fc-2c963f66afa6",
        "images": [
            "https://example.org/faces/mobile-capture-1.jpg",
            "https://example.org/faces/mobile-capture-2.jpg",
            "https://example.org/faces/mobile-capture-3.jpg",
        ],
    },
)


class AttendanceCameraCompareAPIView(APIView):
    permission_classes: ClassVar = [AllowAny]
    parser_classes: ClassVar = [JSONParser, MultiPartParser, FormParser]

    @swagger_auto_schema(
        operation_summary="Mobil compare orqali attendance belgilash",
        operation_description=(
            "**URL:** `POST /{til}/api/v1/attendance-camera/compare/` — odatda `til=uz`, "
            "masalan `/uz/api/v1/attendance-camera/compare/`.\n\n"
            "**Swagger:** *Try it out* → Media type **application/json** tanlang, quyidagi "
            "`prisoner_id` ni o'z bazangizdagi mahkum `pk` bilan almashtiring; `images` ga "
            "server ochadigan **HTTPS** manzillar yoki **data URL** kiriting.\n\n"
            "**Eski JSON (1 ta kalit):** bitta mahkum ID matni kalit, qiymati 3+ URL ro'yxati "
            "bo'ladigan obyekt ham qabul qilinadi (bu formatni Swagger body yozuvida alohida "
            "ko'rsatish qiyin, lekin mobil/client ishlata oladi).\n\n"
            "**multipart/form-data** (Swaggerda kam ishlatiladi): `prisoner_id` matn + "
            "uch marta `images` fayl yoki `front_image1`…`front_image3` — mobil uchun."
        ),
        request_body=ATTENDANCE_CAMERA_COMPARE_JSON_BODY,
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
        if request.FILES:
            prisoner_id, images, error_message = self._extract_multipart_compare(request)
        else:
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

    @staticmethod
    def _uploaded_file_to_data_url(uploaded_file) -> str:
        raw = uploaded_file.read()
        if hasattr(uploaded_file, "seek"):
            uploaded_file.seek(0)
        if len(raw) > MAX_IMAGE_BYTES:
            raise ValueError("Rasm hajmi ruxsat etilgan chegaradan oshib ketdi.")
        content_type = getattr(uploaded_file, "content_type", None) or "image/jpeg"
        if content_type not in ("image/jpeg", "image/jpg", "image/png", "image/webp"):
            content_type = "image/jpeg"
        encoded = base64.b64encode(raw).decode("ascii")
        return f"data:{content_type};base64,{encoded}"

    def _extract_multipart_compare(self, request):
        prisoner_raw = request.data.get("prisoner_id")
        if prisoner_raw is None or str(prisoner_raw).strip() == "":
            return (
                None,
                None,
                "Multipart so'rovda `prisoner_id` matn maydoni majburiy.",
            )

        files = request.FILES.getlist("images")
        if len(files) < 3:
            named = [
                request.FILES.get("front_image1"),
                request.FILES.get("front_image2"),
                request.FILES.get("front_image3"),
            ]
            named = [f for f in named if f]
            if len(named) >= 3:
                files = named
            else:
                numbered = [
                    request.FILES.get("image1"),
                    request.FILES.get("image2"),
                    request.FILES.get("image3"),
                ]
                numbered = [f for f in numbered if f]
                if len(numbered) >= 3:
                    files = numbered

        if len(files) < 3:
            return None, None, "Siz kamida 3 ta rasm yuboring."

        try:
            data_urls = [
                self._uploaded_file_to_data_url(files[0]),
                self._uploaded_file_to_data_url(files[1]),
                self._uploaded_file_to_data_url(files[2]),
            ]
        except ValueError as exc:
            return None, None, str(exc)

        return str(prisoner_raw).strip(), data_urls, None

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
