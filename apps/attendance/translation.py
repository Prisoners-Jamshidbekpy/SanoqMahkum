from modeltranslation.translator import TranslationOptions, register

from .models import AttendanceObject, AttendanceRecord, FaceIDDevice


@register(FaceIDDevice)
class FaceIDDeviceTranslationOptions(TranslationOptions):
    fields = ("device_name", "device_type")


@register(AttendanceObject)
class AttendanceObjectTranslationOptions(TranslationOptions):
    fields = ("name",)


@register(AttendanceRecord)
class AttendanceRecordTranslationOptions(TranslationOptions):
    fields = ("note",)
