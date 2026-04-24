from datetime import timedelta

from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from apps.base.choices import Gender
from apps.common.models import Object
from apps.prisoners.management.fake_data import (
    PSYCHOLOGICAL_EVALUATIONS,
    build_birthplace,
    build_identity,
    build_unique_phone,
    build_unique_pinfl,
    create_fake,
    get_indexed_triplet,
    pick_danger_level,
    translated_fields,
)
from apps.prisoners.models import Disability, Prisoner, PrisonerStatus, Sentence_Term


class Command(BaseCommand):
    help = (
        "Create fake prisoners with valid location relations and "
        "3-language translated psychological evaluation."
    )

    def add_arguments(self, parser):
        parser.add_argument("number", type=int, nargs="?", default=1)
        parser.add_argument("--seed", type=int, default=105)
        parser.add_argument(
            "--with-sentence-terms",
            action="store_true",
            help="Automatically create one sentence term for each created prisoner.",
        )
        parser.add_argument(
            "--object-id",
            type=int,
            help="Only create prisoners inside one object id.",
        )

    def handle(self, *args, **options):
        total = options["number"]
        if total <= 0:
            raise CommandError("`number` 0 dan katta bo'lishi kerak.")

        objects = self._get_objects(options)
        if not objects:
            raise CommandError("Hech qanday object topilmadi. Avval common fake data yaratilsin.")

        disabilities = list(Disability._default_manager.order_by("id"))
        statuses = list(PrisonerStatus._default_manager.order_by("id"))
        fake = create_fake(options["seed"])

        created = 0
        terms_created = 0
        today = timezone.now().date()

        for index in range(total):
            placement = objects[index % len(objects)]
            identity = build_identity(index)
            gender = Gender.MALE if index % 2 == 0 else Gender.FEMALE
            evaluation_uz, evaluation_uz_cyrl, evaluation_ru = get_indexed_triplet(
                PSYCHOLOGICAL_EVALUATIONS,
                index,
            )
            birth_date = today - timedelta(days=(20 + (index % 35)) * 365)
            sentencing_date = today - timedelta(days=(30 + index) * 20)
            disability = (
                disabilities[index % len(disabilities)] if disabilities and index % 3 == 0 else None
            )
            status = statuses[index % len(statuses)] if statuses else None

            prisoner = Prisoner._default_manager.create(
                pinfl=build_unique_pinfl(index + 1),
                **identity,
                gender=gender,
                birth_date=birth_date,
                citizenship="Uzbekistan",
                passport_id=f"FA-{1000000 + index}",
                birthplace=build_birthplace(index),
                nationality="O'zbek",
                permanent_residence=fake.address(),
                register_add=fake.address(),
                last_add=fake.address(),
                phone=build_unique_phone(index + 1),
                family_info=fake.text(max_nb_chars=120),
                emergency_contact_person=fake.name(),
                date_of_sentencing=sentencing_date,
                disability=disability,
                escape_attempts=index % 4,
                danger_level=pick_danger_level(index),
                **translated_fields(
                    "psychological_evaluation",
                    evaluation_uz,
                    evaluation_uz_cyrl,
                    evaluation_ru,
                ),
                region=placement.colony.province.region,
                province=placement.colony.province,
                colony=placement.colony,
                place_object=placement,
                status=status,
                active_prisoner=index % 7 != 0,
                extra_data={
                    "fake_source": "management_command",
                    "object_id": placement.id,
                },
            )
            created += 1

            if options["with_sentence_terms"]:
                term_years = (index % 10) + 1
                term_months = (index * 2) % 12
                term_days = (index * 5) % 30
                Sentence_Term._default_manager.create(
                    prisoner=prisoner,
                    term_years=term_years,
                    term_months=term_months,
                    term_days=term_days,
                    term_text=f"{term_years} yil {term_months} oy {term_days} kun",
                    term_text_uz=f"{term_years} yil {term_months} oy {term_days} kun",
                    term_text_uz_cyrl=f"{term_years} йил {term_months} ой {term_days} кун",
                    term_text_ru=f"{term_years} лет {term_months} месяцев {term_days} дней",
                )
                terms_created += 1

            self.stdout.write(
                self.style.SUCCESS(
                    f"{prisoner.full_name} | {prisoner.region} | "
                    f"{prisoner.province} | {prisoner.colony} | {prisoner.place_object}"
                )
            )

        self.stdout.write("")
        self.stdout.write(self.style.SUCCESS(f"Created: {created}"))
        if options["with_sentence_terms"]:
            self.stdout.write(self.style.SUCCESS(f"Sentence terms created: {terms_created}"))

    def _get_objects(self, options):
        object_id = options.get("object_id")
        queryset = Object._default_manager.select_related(
            "colony",
            "colony__province",
            "colony__province__region",
        ).order_by("id")

        if object_id:
            queryset = queryset.filter(pk=object_id)
            if not queryset.exists():
                raise CommandError(f"Object id={object_id} topilmadi.")

        return list(queryset)
