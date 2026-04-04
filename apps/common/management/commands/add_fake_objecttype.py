from django.core.management.base import BaseCommand

from apps.common.models import ObjectType

OBJECT_TYPES = [
    {
        "name_uz": "Manzil koloniyada",
        "name_uz_cyrl": "Манзил колонияда",
        "name_ru": "В колонии-поселении",
        "addition_info_uz": "Mahkum vaqtincha manzil koloniyada saqlanadi.",
        "addition_info_uz_cyrl": "Маҳкум вақтинча манзил колонияда сақланади.",
        "addition_info_ru": "Заключённый временно размещается в колонии-поселении.",
    },
    {
        "name_uz": "Shartnoma obyektida",
        "name_uz_cyrl": "Шартнома объектида",
        "name_ru": "На договорном объекте",
        "addition_info_uz": "Mahkum shartnoma asosidagi obyekt hududida joylashtiriladi.",
        "addition_info_uz_cyrl": "Маҳкум шартнома асосидаги объект ҳудудида жойлаштирилади.",
        "addition_info_ru": "Заключённый размещается на территории договорного объекта.",
    },
    {
        "name_uz": "Hududiy shifoxonada",
        "name_uz_cyrl": "Ҳудудий шифохонада",
        "name_ru": "В территориальной больнице",
        "addition_info_uz": "Mahkum tibbiy kuzatuv ostida hududiy shifoxonada bo'ladi.",
        "addition_info_uz_cyrl": "Маҳкум тиббий кузатув остида ҳудудий шифохонада бўлади.",
        "addition_info_ru": (
            "Заключённый находится под медицинским наблюдением в территориальной больнице."
        ),
    },
    {
        "name_uz": "Hududiy mehmonxonada",
        "name_uz_cyrl": "Ҳудудий меҳмонхонада",
        "name_ru": "В территориальной гостинице",
        "addition_info_uz": "Mahkum maxsus ruxsat asosida hududiy mehmonxonada saqlanadi.",
        "addition_info_uz_cyrl": "Маҳкум махсус рухсат асосида ҳудудий меҳмонхонада сақланади.",
        "addition_info_ru": (
            "Заключённый содержится в территориальной гостинице по специальному разрешению."
        ),
    },
    {
        "name_uz": "Uyida",
        "name_uz_cyrl": "Уйида",
        "name_ru": "По месту жительства",
        "addition_info_uz": "Mahkum uy sharoitida nazorat ostida bo'ladi.",
        "addition_info_uz_cyrl": "Маҳкум уй шароитида назорат остида бўлади.",
        "addition_info_ru": "Заключённый находится под контролем по месту жительства.",
    },
    {
        "name_uz": "Noma'lum manzilda",
        "name_uz_cyrl": "Номаълум манзилда",
        "name_ru": "По неизвестному адресу",
        "addition_info_uz": "Mahkumning joylashuvi vaqtincha noma'lum deb qayd etilgan.",
        "addition_info_uz_cyrl": "Маҳкумнинг жойлашуви вақтинча номаълум деб қайд этилган.",
        "addition_info_ru": "Местонахождение заключённого временно отмечено как неизвестное.",
    },
    {
        "name_uz": "Tergov hibsxonasida",
        "name_uz_cyrl": "Тергов ҳибсхонасида",
        "name_ru": "В следственном изоляторе",
        "addition_info_uz": "Mahkum tergov hibsxonasida saqlanmoqda.",
        "addition_info_uz_cyrl": "Маҳкум тергов ҳибсхонасида сақланмоқда.",
        "addition_info_ru": "Заключённый содержится в следственном изоляторе.",
    },
    {
        "name_uz": "JIEBda",
        "name_uz_cyrl": "ЖИЕБда",
        "name_ru": "В УИИП",
        "addition_info_uz": "Mahkum JIEB nazorati ostida joylashtirilgan.",
        "addition_info_uz_cyrl": "Маҳкум ЖИЕБ назорати остида жойлаштирилган.",
        "addition_info_ru": "Заключённый находится под контролем УИИП.",
    },
]


class Command(BaseCommand):
    help = "Create or update fake object types with Uzbek Latin, Uzbek Cyrillic, and Russian names."

    def handle(self, *args, **options):
        created = 0
        updated = 0

        for item in OBJECT_TYPES:
            object_type, is_created = ObjectType._default_manager.update_or_create(
                name=item["name_uz"],
                defaults={
                    "name": item["name_uz"],
                    "name_uz": item["name_uz"],
                    "name_uz_cyrl": item["name_uz_cyrl"],
                    "name_ru": item["name_ru"],
                    "addition_info_uz": item["addition_info_uz"],
                    "addition_info_uz_cyrl": item["addition_info_uz_cyrl"],
                    "addition_info_ru": item["addition_info_ru"],
                },
            )
            created += int(is_created)
            updated += int(not is_created)

            self.stdout.write(
                self.style.SUCCESS(
                    f"{object_type.name} / {object_type.name_uz_cyrl} / {object_type.name_ru}"
                )
            )

        self.stdout.write("")
        self.stdout.write(self.style.SUCCESS(f"Created: {created}"))
        self.stdout.write(self.style.SUCCESS(f"Updated: {updated}"))
