from modeltranslation.translator import TranslationOptions, register

from .models import (
    CriminalArticle,
    Disability,
    Disease,
    Prisoner,
    PrisonerStatus,
    Sentence_Term,
)


@register(Disability)
class DisabilityTranslationOptions(TranslationOptions):
    fields = ("type_name", "additional_info")


@register(Prisoner)
class PrisonerTranslationOptions(TranslationOptions):
    fields = ("psychological_evaluation",)


@register(CriminalArticle)
class CriminalArticleTranslationOptions(TranslationOptions):
    fields = ("description",)


@register(Sentence_Term)
class SentenceTermTranslationOptions(TranslationOptions):
    fields = ("term_text",)


@register(Disease)
class DiseaseTranslationOptions(TranslationOptions):
    fields = ("name", "description")


# @register(PrisonerStatus)
# class PrisonerStatusTranslationOptions(TranslationOptions):
#     fields = ("name", "additional_info")
