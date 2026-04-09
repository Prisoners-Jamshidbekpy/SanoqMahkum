from django.core.management.base import BaseCommand, CommandError

from apps.prisoners.management.fake_data import (
    create_localized_fakes,
    translated_fields,
)
from apps.prisoners.models import CriminalArticle


class Command(BaseCommand):
    help = "Create or update fake criminal articles with translated descriptions."

    def add_arguments(self, parser):
        parser.add_argument("number", type=int, nargs="?", default=1)
        parser.add_argument(
            "--start-number",
            type=int,
            default=101,
            help="Starting criminal article number. Defaults to 101.",
        )
        parser.add_argument("--seed", type=int, default=104)

    def handle(self, *args, **options):
        total = options["number"]
        if total <= 0:
            raise CommandError("`number` 0 dan katta bo'lishi kerak.")

        fake, fake_ru = create_localized_fakes(options["seed"])
        created = 0
        current_number = options["start_number"]

        for _index in range(total):
            part = fake.random_int(min=1, max=5)
            article_number = f"{current_number}-modda {part}-qism"
            article = CriminalArticle._default_manager.create(
                article_number=article_number,
                **translated_fields(
                    "description",
                    fake.text(max_nb_chars=140),
                    fake.text(max_nb_chars=140),
                    fake_ru.text(max_nb_chars=140),
                ),
            )
            created += 1
            current_number += 1
            self.stdout.write(self.style.SUCCESS(f"{article.article_number}"))

        self.stdout.write("")
        self.stdout.write(self.style.SUCCESS(f"Created: {created}"))
