from typing import ClassVar

from kombu.exceptions import OperationalError
from rest_framework import status
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.attendance.services import extract_request_payload, should_enqueue_payload
from apps.attendance.tasks import process_faceid_event_task


class FaceIDEventWebhookAPIView(APIView):
    authentication_classes: ClassVar = []
    permission_classes: ClassVar = [AllowAny]
    parser_classes: ClassVar = [MultiPartParser, FormParser, JSONParser]

    def post(self, request, *args, **kwargs):
        payload = extract_request_payload(request)
        should_enqueue, reason, extracted = should_enqueue_payload(payload)
        if not should_enqueue:
            return Response(
                {
                    "detail": "SKIPPED",
                    "queued": False,
                    "reason": reason,
                    "employee_no": extracted.employee_no,
                },
                status=status.HTTP_200_OK,
            )

        try:
            task = process_faceid_event_task.delay(payload)
        except OperationalError:
            return Response(
                {
                    "detail": "BROKER_UNAVAILABLE",
                    "queued": False,
                    "reason": "celery_broker_unavailable",
                    "employee_no": extracted.employee_no,
                },
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )
        return Response(
            {
                "detail": "OK",
                "queued": True,
                "task_id": task.id,
                "employee_no": extracted.employee_no,
            },
            status=status.HTTP_200_OK,
        )
