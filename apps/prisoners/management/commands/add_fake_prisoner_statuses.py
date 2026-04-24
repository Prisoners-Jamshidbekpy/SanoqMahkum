from django.core.management.base import BaseCommand, CommandError

from apps.prisoners.management.fake_data import (
    build_three_language_label,
    create_localized_fakes,
    translated_fields,
)
from apps.prisoners.models import PrisonerStatus


class Command(BaseCommand):
    help = (
        "Create or update fake prisoner statuses with Uzbek Latin, "
        "Uzbek Cyrillic, and Russian translations."
    )

    def add_arguments(self, parser):
        parser.add_argument("number", type=int, nargs="?", default=1)
        parser.add_argument("--seed", type=int, default=103)

    def handle(self, *args, **options):
        total = options["number"]
        if total <= 0:
            raise CommandError("`number` 0 dan katta bo'lishi kerak.")

        fake, fake_ru = create_localized_fakes(options["seed"])
        created = 0

        for index in range(total):
            name_uz, name_uz_cyrl, name_ru = build_three_language_label(
                "Status",
                "Статус",
                fake.word().title(),
                fake_ru.word().title(),
                index + 1,
            )
            status_obj = PrisonerStatus._default_manager.create(
                **translated_fields("name", name_uz, name_uz_cyrl, name_ru),
                **translated_fields(
                    "additional_info",
                    fake.sentence(nb_words=7),
                    fake.sentence(nb_words=7),
                    fake_ru.sentence(nb_words=7),
                ),
            )
            created += 1
            self.stdout.write(
                self.style.SUCCESS(
                    f"{status_obj.name} / {status_obj.name_uz_cyrl} / {status_obj.name_ru}"
                )
            )

        self.stdout.write("")
        self.stdout.write(self.style.SUCCESS(f"Created: {created}"))
