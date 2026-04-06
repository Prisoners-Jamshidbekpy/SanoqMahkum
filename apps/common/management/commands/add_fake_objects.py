from django.core.management.base import BaseCommand, CommandError
from faker import Faker

from apps.common.models import Colony, Object, ObjectType


class Command(BaseCommand):
    help = (
        "Create a requested total number of fake objects linked to existing "
        "colonies and object types."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "number",
            type=int,
            nargs="?",
            default=1,
            help="Total number of fake objects to create.",
        )
        parser.add_argument(
            "--start-unique-id",
            type=int,
            default=500001,
            help="Starting unique_id for fake objects. Defaults to 500001.",
        )
        parser.add_argument(
            "--colony-id",
            type=int,
            help="Only create fake objects for one colony id.",
        )
        parser.add_argument(
            "--seed",
            type=int,
            default=99,
            help="Seed for Faker randomness. Defaults to 99.",
        )

    def handle(self, *args, **options):
        colonies = self._get_colonies(options)
        object_types = list(ObjectType._default_manager.order_by("id"))

        if not colonies:
            raise CommandError(
                "Hech qanday colony topilmadi. Avval fake yoki real colony yarating."
            )
        if not object_types:
            raise CommandError(
                "Hech qanday object type topilmadi. "
                "Avval `add_fake_objecttype` commandini yurgizing."
            )

        total = options["number"]
        if total <= 0:
            raise CommandError("`number` 0 dan katta bo'lishi kerak.")

        fake = Faker()
        fake.seed_instance(options["seed"])

        next_unique_id = options["start_unique_id"]
        if not 100000 <= next_unique_id <= 999999:
            raise CommandError("Object unique_id 6 xonali bo'lishi kerak.")
        created = 0
        updated = 0

        for index in range(total):
            colony = colonies[index % len(colonies)]
            object_type = object_types[index % len(object_types)]

            colony_name_uz = getattr(colony, "name_uz", None) or colony.name
            colony_name_uz_cyrl = getattr(colony, "name_uz_cyrl", None) or colony.name
            colony_name_ru = getattr(colony, "name_ru", None) or colony.name

            type_name_uz = getattr(object_type, "name_uz", None) or object_type.name
            type_name_uz_cyrl = getattr(object_type, "name_uz_cyrl", None) or object_type.name
            type_name_ru = getattr(object_type, "name_ru", None) or object_type.name

            serial = fake.random_int(min=1, max=99)
            capacity = fake.random_int(min=20, max=250)
            sector = fake.random_int(min=1, max=10)
            block = fake.random_int(min=1, max=15)

            obj, is_created = Object._default_manager.update_or_create(
                unique_id=next_unique_id,
                defaults={
                    "colony": colony,
                    "object_type": object_type,
                    "capacity": capacity,
                    "name": f"{type_name_uz} {serial}-obyekt",
                    "name_uz": f"{type_name_uz} {serial}-obyekt",
                    "name_uz_cyrl": f"{type_name_uz_cyrl} {serial}-объект",
                    "name_ru": f"{type_name_ru} объект {serial}",
                    "addition_info_uz": (
                        f"{colony_name_uz} hududidagi {capacity} o'rinli obyekt. "
                        f"{sector}-sektor, {block}-blok."
                    ),
                    "addition_info_uz_cyrl": (
                        f"{colony_name_uz_cyrl} ҳудудидаги {capacity} ўринли объект. "
                        f"{sector}-сектор, {block}-блок."
                    ),
                    "addition_info_ru": (
                        f"Объект на территории '{colony_name_ru}', вместимость {capacity}. "
                        f"Сектор {sector}, блок {block}."
                    ),
                },
            )
            created += int(is_created)
            updated += int(not is_created)
            next_unique_id += 1

            self.stdout.write(
                self.style.SUCCESS(
                    f"{obj.unique_id}: {obj.name} / {obj.name_uz_cyrl} / {obj.name_ru}"
                )
            )

        self.stdout.write("")
        self.stdout.write(self.style.SUCCESS(f"Created: {created}"))
        self.stdout.write(self.style.SUCCESS(f"Updated: {updated}"))

    def _get_colonies(self, options):
        colony_id = options.get("colony_id")
        queryset = Colony._default_manager.select_related("province", "province__region").order_by(
            "id"
        )

        if colony_id:
            queryset = queryset.filter(pk=colony_id)
            if not queryset.exists():
                raise CommandError(f"Colony id={colony_id} topilmadi.")

        return list(queryset)


COMMAND = "python manage.py add_fake_objects 10"
