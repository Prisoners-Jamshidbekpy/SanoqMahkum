from modeltranslation.translator import TranslationOptions, register

from .models import Dummy


@register(Dummy)
class DummyTranslationOptions(TranslationOptions):
    fields = ("name",)
