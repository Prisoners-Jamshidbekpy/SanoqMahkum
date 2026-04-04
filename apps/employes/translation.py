from modeltranslation.translator import TranslationOptions, register

from .models import Employe


@register(Employe)
class EmployeTranslationOptions(TranslationOptions):
    fields = ("division", "position")
