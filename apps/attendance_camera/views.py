from typing import ClassVar

from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.prisoners.models import Prisoner

from .compare_engine import CompareEngineError
from .services import build_compare_payload, mark_prisoner_present_via_mobile, send_compare_request


class AttendanceCameraCompareAPIView(APIView):
    permission_classes: ClassVar = [AllowAny]

    def post(self, request, *args, **kwargs):
        if not isinstance(request.data, dict) or not request.data:
            return Response(
                {"detail": "Payload prisoner_id -> images list ko'rinishida bo'lishi kerak."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if len(request.data) != 1:
            return Response(
                {"detail": "Payload ichida faqat bitta prisoner_id bo'lishi kerak."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        prisoner_id, images = next(iter(request.data.items()))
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

    def _process_prisoner_compare(self, *, prisoner_id: str, images, build_absolute_uri):
        matched_response = {"user_id": prisoner_id, "matched": False}
        if not isinstance(images, list) or not images:
            return matched_response

        prisoner = Prisoner.objects.filter(pk=prisoner_id).first()
        if prisoner is None:
            return matched_response

        compare_payload = build_compare_payload(
            prisoner,
            [str(image) for image in images],
            build_absolute_uri,
        )
        if not compare_payload["back_image"]:
            return matched_response

        try:
            compare_response = send_compare_request(compare_payload)
        except (CompareEngineError, ValueError):
            return matched_response
        if bool(compare_response.get("matched")):
            mark_prisoner_present_via_mobile(prisoner)
            return {"user_id": prisoner_id, "matched": True}
        return matched_response
