from modeltranslation.translator import TranslationOptions, register

from .models import Colony, Object, ObjectType, Province, Region


@register(Region)
class RegionTranslationOptions(TranslationOptions):
    fields = ("name", "addition_info")


@register(Province)
class ProvinceTranslationOptions(TranslationOptions):
    fields = ("name", "addition_info")


@register(Colony)
class ColonyTranslationOptions(TranslationOptions):
    fields = ("name", "addition_info")


@register(ObjectType)
class ObjectTypeTranslationOptions(TranslationOptions):
    fields = ("name", "addition_info")


@register(Object)
class ObjectTranslationOptions(TranslationOptions):
    fields = ("name", "addition_info")
