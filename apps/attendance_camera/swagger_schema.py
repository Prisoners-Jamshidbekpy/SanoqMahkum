"""Swagger UI uchun compare endpoint: fayl yuklash (multipart) hujjatlanadi.

DRF-yasg oddiy holatda JSON + multipart parser birga bo'lsa faqat JSON body
chiqaradi. Bu yerda `get_consumes` ni multipart bilan almashtirib, formData
parametrlarini (FILE) qo'llab-quvvatlaymiz. Haqiqiy API JSON ni ham qabul
qiladi — batafsil `views` dagi operation_description.
"""

from __future__ import annotations

from drf_yasg import openapi
from drf_yasg.inspectors import SwaggerAutoSchema


class AttendanceCameraCompareSwaggerAutoSchema(SwaggerAutoSchema):
    def get_consumes(self):
        return ["multipart/form-data"]


ATTENDANCE_CAMERA_COMPARE_SWAGGER_FORM_PARAMETERS = [
    openapi.Parameter(
        "prisoner_id",
        openapi.IN_FORM,
        description="Mahkum birlamchi kaliti (`Prisoner.pk`).",
        type=openapi.TYPE_STRING,
        required=True,
    ),
    openapi.Parameter(
        "front_image1",
        openapi.IN_FORM,
        description="Birinchi front surat (jpeg/png/webp).",
        type=openapi.TYPE_FILE,
        required=True,
    ),
    openapi.Parameter(
        "front_image2",
        openapi.IN_FORM,
        description="Ikkinchi front surat.",
        type=openapi.TYPE_FILE,
        required=True,
    ),
    openapi.Parameter(
        "front_image3",
        openapi.IN_FORM,
        description="Uchinchi front surat.",
        type=openapi.TYPE_FILE,
        required=True,
    ),
]
