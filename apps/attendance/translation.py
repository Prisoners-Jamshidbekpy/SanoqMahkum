from modeltranslation.translator import TranslationOptions, register

from .models import AttendanceRecord, FaceIDDevice, FaceIDEvent


@register(FaceIDDevice)
class FaceIDDeviceTranslationOptions(TranslationOptions):
    fields = ("device_name", "device_type")


@register(FaceIDEvent)
class FaceIDEventTranslationOptions(TranslationOptions):
    fields = ("processing_note",)


@register(AttendanceRecord)
class AttendanceRecordTranslationOptions(TranslationOptions):
    fields = ("note",)
