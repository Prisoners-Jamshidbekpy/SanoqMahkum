from django.core.management.base import BaseCommand, CommandError

from apps.common.models import Province, Region

DEFAULT_REGION = {
    "unique_id": 1,
    "name_uz": "O'zbekiston",
    "name_uz_cyrl": "Ўзбекистон",
    "name_ru": "Узбекистан",
}

PROVINCES = [
    {
        "unique_id": 1726,
        "name_uz": "Toshkent shahri",
        "name_uz_cyrl": "Тошкент шахри",
        "name_ru": "Город Ташкент",
    },
    {
        "unique_id": 1727,
        "name_uz": "Toshkent viloyati",
        "name_uz_cyrl": "Тошкент вилояти",
        "name_ru": "Ташкентская область",
    },
    {
        "unique_id": 1718,
        "name_uz": "Samarqand viloyati",
        "name_uz_cyrl": "Самарқанд вилояти",
        "name_ru": "Самаркандская область",
    },
    {
        "unique_id": 1706,
        "name_uz": "Buxoro viloyati",
        "name_uz_cyrl": "Бухоро вилояти",
        "name_ru": "Бухарская область",
    },
    {
        "unique_id": 1730,
        "name_uz": "Farg'ona viloyati",
        "name_uz_cyrl": "Фарғона вилояти",
        "name_ru": "Ферганская область",
    },
    {
        "unique_id": 1703,
        "name_uz": "Andijon viloyati",
        "name_uz_cyrl": "Андижон вилояти",
        "name_ru": "Андижанская область",
    },
    {
        "unique_id": 1714,
        "name_uz": "Namangan viloyati",
        "name_uz_cyrl": "Наманган вилояти",
        "name_ru": "Наманганская область",
    },
    {
        "unique_id": 1710,
        "name_uz": "Qashqadaryo viloyati",
        "name_uz_cyrl": "Қашқадарё вилояти",
        "name_ru": "Кашкадарьинская область",
    },
    {
        "unique_id": 1712,
        "name_uz": "Navoiy viloyati",
        "name_uz_cyrl": "Навоий вилояти",
        "name_ru": "Навоийская область",
    },
    {
        "unique_id": 1708,
        "name_uz": "Jizzax viloyati",
        "name_uz_cyrl": "Жиззах вилояти",
        "name_ru": "Джизакская область",
    },
    {
        "unique_id": 1724,
        "name_uz": "Sirdaryo viloyati",
        "name_uz_cyrl": "Сирдарё вилояти",
        "name_ru": "Сырдарьинская область",
    },
    {
        "unique_id": 1733,
        "name_uz": "Xorazm viloyati",
        "name_uz_cyrl": "Хоразм вилояти",
        "name_ru": "Хорезмская область",
    },
    {
        "unique_id": 1722,
        "name_uz": "Surxondaryo viloyati",
        "name_uz_cyrl": "Сурхондарё вилояти",
        "name_ru": "Сурхандарьинская область",
    },
    {
        "unique_id": 1735,
        "name_uz": "Qoraqalpog'iston Respublikasi",
        "name_uz_cyrl": "Қорақалпоғистон Республикаси",
        "name_ru": "Республика Каракалпакстан",
    },
]


class Command(BaseCommand):
    help = "Create or update provinces with Uzbek Latin, Uzbek Cyrillic, and Russian names."

    def add_arguments(self, parser):
        parser.add_argument(
            "--region-id",
            type=int,
            help="Attach provinces to an existing region id.",
        )
        parser.add_argument(
            "--region-unique-id",
            type=int,
            help="Attach provinces to an existing region unique_id.",
        )
        parser.add_argument(
            "--create-default-region",
            action="store_true",
            help="Create default 'O'zbekiston' region when no matching region exists.",
        )

    def handle(self, *args, **options):
        region = self._resolve_region(options)
        created = 0
        updated = 0

        for item in PROVINCES:
            province, is_created = Province.objects.update_or_create(
                unique_id=item["unique_id"],
                defaults={
                    "region": region,
                    "name": item["name_uz"],
                    "name_uz": item["name_uz"],
                    "name_uz_cyrl": item["name_uz_cyrl"],
                    "name_ru": item["name_ru"],
                },
            )
            created += int(is_created)
            updated += int(not is_created)
            self.stdout.write(
                self.style.SUCCESS(
                    f"{province.unique_id}: {province.name} / {province.name_uz_cyrl} / "
                    f"{province.name_ru}"
                )
            )

        self.stdout.write("")
        self.stdout.write(self.style.SUCCESS(f"Region: {region.name}"))
        self.stdout.write(self.style.SUCCESS(f"Created: {created}"))
        self.stdout.write(self.style.SUCCESS(f"Updated: {updated}"))

    def _resolve_region(self, options) -> Region:
        region_id = options.get("region_id")
        region_unique_id = options.get("region_unique_id")

        if region_id:
            try:
                return Region.objects.get(pk=region_id)
            except Region.DoesNotExist as exc:
                raise CommandError(f"Region id={region_id} topilmadi.") from exc

        if region_unique_id:
            try:
                return Region.objects.get(unique_id=region_unique_id)
            except Region.DoesNotExist as exc:
                raise CommandError(f"Region unique_id={region_unique_id} topilmadi.") from exc

        regions = Region.objects.order_by("id")
        if regions.count() == 1:
            return regions.first()

        if regions.exists() and regions.count() > 1:
            raise CommandError(
                "Bir nechta region mavjud. `--region-id` yoki `--region-unique-id` bering."
            )

        if options.get("create_default_region"):
            region, _ = Region.objects.update_or_create(
                unique_id=DEFAULT_REGION["unique_id"],
                defaults={
                    "name": DEFAULT_REGION["name_uz"],
                    "name_uz": DEFAULT_REGION["name_uz"],
                    "name_uz_cyrl": DEFAULT_REGION["name_uz_cyrl"],
                    "name_ru": DEFAULT_REGION["name_ru"],
                },
            )
            return region

        raise CommandError(
            "Hech qanday region topilmadi. Avval region yarating yoki "
            "`--create-default-region` bilan commandni ishga tushiring."
        )
