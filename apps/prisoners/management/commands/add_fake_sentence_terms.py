from django.core.management.base import BaseCommand, CommandError

from apps.prisoners.management.fake_data import build_term_text, translated_fields
from apps.prisoners.models import Prisoner, Sentence_Term


class Command(BaseCommand):
    help = (
        "Create or update fake sentence terms for existing prisoners "
        "with Uzbek Latin, Uzbek Cyrillic, and Russian translations."
    )

    def add_arguments(self, parser):
        parser.add_argument("number", type=int, nargs="?", default=1)
        parser.add_argument(
            "--prisoner-id",
            type=int,
            help="Only create sentence terms for one prisoner id.",
        )

    def handle(self, *args, **options):
        total = options["number"]
        if total <= 0:
            raise CommandError("`number` 0 dan katta bo'lishi kerak.")

        prisoners = self._get_prisoners(options)
        if not prisoners:
            raise CommandError(
                "Hech qanday prisoner topilmadi. Avval `add_fake_prisoners` ishlating."
            )

        created = 0
        updated = 0

        for index in range(total):
            prisoner = prisoners[index % len(prisoners)]
            years = (index % 12) + 1
            months = (index * 2) % 12
            days = (index * 3) % 30
            term_uz, term_uz_cyrl, term_ru = build_term_text(index, years, months, days)
            term = Sentence_Term._default_manager.create(
                prisoner=prisoner,
                term_years=years,
                term_months=months,
                term_days=days,
                **translated_fields("term_text", term_uz, term_uz_cyrl, term_ru),
            )
            created += 1
            self.stdout.write(
                self.style.SUCCESS(
                    f"{prisoner.full_name}: {term.term_text} / "
                    f"{term.term_text_uz_cyrl} / {term.term_text_ru}"
                )
            )

        self.stdout.write("")
        self.stdout.write(self.style.SUCCESS(f"Created: {created}"))
        self.stdout.write(self.style.SUCCESS(f"Updated: {updated}"))

    def _get_prisoners(self, options):
        prisoner_id = options.get("prisoner_id")
        queryset = Prisoner._default_manager.order_by("id")

        if prisoner_id:
            queryset = queryset.filter(pk=prisoner_id)
            if not queryset.exists():
                raise CommandError(f"Prisoner id={prisoner_id} topilmadi.")

        return list(queryset)
