from django.core.management.base import BaseCommand

from apps.common.models import Region

FAKE_REGIONS = [
    {
        "name_uz": "Mintaqa 1",
        "name_uz_cyrl": "Минтақа 1",
        "name_ru": "Регион 1",
    },
    {
        "name_uz": "Mintaqa 2",
        "name_uz_cyrl": "Минтақа 2",
        "name_ru": "Регион 2",
    },
    {
        "name_uz": "Mintaqa 3",
        "name_uz_cyrl": "Минтақа 3",
        "name_ru": "Регион 3",
    },
    {
        "name_uz": "Mintaqa 4",
        "name_uz_cyrl": "Минтақа 4",
        "name_ru": "Регион 4",
    },
    {
        "name_uz": "Mintaqa 5",
        "name_uz_cyrl": "Минтақа 5",
        "name_ru": "Регион 5",
    },
    {
        "name_uz": "Mintaqa 6",
        "name_uz_cyrl": "Минтақа 6",
        "name_ru": "Регион 6",
    },
]


class Command(BaseCommand):
    help = "Create or update 6 fake regions with Uzbek Latin, Uzbek Cyrillic, and Russian names."

    def add_arguments(self, parser):
        parser.add_argument(
            "--start-unique-id",
            type=int,
            default=9001,
            help="Starting unique_id for fake regions. Defaults to 9001.",
        )

    def handle(self, *args, **options):
        start_unique_id = options["start_unique_id"]
        created = 0
        updated = 0

        for offset, item in enumerate(FAKE_REGIONS):
            unique_id = start_unique_id + offset
            region, is_created = Region.objects.update_or_create(
                unique_id=unique_id,
                defaults={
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
                    f"{region.unique_id}: {region.name} / {region.name_uz_cyrl} / {region.name_ru}"
                )
            )

        self.stdout.write("")
        self.stdout.write(self.style.SUCCESS(f"Created: {created}"))
        self.stdout.write(self.style.SUCCESS(f"Updated: {updated}"))
