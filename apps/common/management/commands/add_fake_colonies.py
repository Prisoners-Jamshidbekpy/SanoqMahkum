from django.core.management.base import BaseCommand, CommandError
from faker import Faker

from apps.common.models import Colony, Province


class Command(BaseCommand):
    help = (
        "Create a requested total number of fake colonies with Uzbek Latin, "
        "Uzbek Cyrillic, and Russian names."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "number",
            type=int,
            nargs="?",
            default=1,
            help="Total number of fake colonies to create.",
        )
        parser.add_argument(
            "--start-unique-id",
            type=int,
            default=30001,
            help="Starting unique_id for fake colonies. Defaults to 30001.",
        )
        parser.add_argument(
            "--province-id",
            type=int,
            help="Only create fake colonies for one province id.",
        )
        parser.add_argument(
            "--seed",
            type=int,
            default=42,
            help="Seed for Faker randomness. Defaults to 42.",
        )

    def handle(self, *args, **options):
        provinces = self._get_provinces(options)
        if not provinces:
            raise CommandError("Hech qanday province topilmadi. Avval viloyatlarni yarating.")

        total = options["number"]
        if total <= 0:
            raise CommandError("`number` 0 dan katta bo'lishi kerak.")

        next_unique_id = options["start_unique_id"]
        if not 10000 <= next_unique_id <= 99999:
            raise CommandError("Colony unique_id 5 xonali bo'lishi kerak.")
        fake = Faker()
        fake.seed_instance(options["seed"])

        created = 0
        updated = 0

        for index in range(total):
            province = provinces[index % len(provinces)]
            province_name_uz = getattr(province, "name_uz", None) or province.name
            province_name_uz_cyrl = getattr(province, "name_uz_cyrl", None) or province.name
            province_name_ru = getattr(province, "name_ru", None) or province.name

            serial = fake.random_int(min=1, max=50)
            sector = fake.random_int(min=1, max=8)
            block = fake.random_int(min=1, max=12)
            post = fake.random_int(min=1, max=20)

            colony, is_created = Colony._default_manager.update_or_create(
                unique_id=next_unique_id,
                defaults={
                    "province": province,
                    "name": f"{province_name_uz} {serial}-son manzil koloniyasi",
                    "name_uz": f"{province_name_uz} {serial}-son manzil koloniyasi",
                    "name_uz_cyrl": f"{province_name_uz_cyrl} {serial}-сон манзил колонияси",
                    "name_ru": f"Колония-поселение №{serial} ({province_name_ru})",
                    "addition_info_uz": (
                        f"{province_name_uz} hududidagi {sector}-sektor, {block}-blok, {post}-post."
                    ),
                    "addition_info_uz_cyrl": (
                        f"{province_name_uz_cyrl} ҳудудидаги {sector}-сектор, "
                        f"{block}-блок, {post}-пост."
                    ),
                    "addition_info_ru": (
                        f"{province_name_ru}, сектор {sector}, блок {block}, пост {post}."
                    ),
                },
            )
            created += int(is_created)
            updated += int(not is_created)
            next_unique_id += 1

            self.stdout.write(
                self.style.SUCCESS(
                    f"{colony.unique_id}: {colony.name} / {colony.name_uz_cyrl} / {colony.name_ru}"
                )
            )

        self.stdout.write("")
        self.stdout.write(self.style.SUCCESS(f"Created: {created}"))
        self.stdout.write(self.style.SUCCESS(f"Updated: {updated}"))

    def _get_provinces(self, options):
        province_id = options.get("province_id")
        queryset = Province.objects.select_related("region").order_by("id")

        if province_id:
            queryset = queryset.filter(pk=province_id)
            if not queryset.exists():
                raise CommandError(f"Province id={province_id} topilmadi.")

        return list(queryset)


COMMAND = "python manage.py add_fake_colonies 10"
