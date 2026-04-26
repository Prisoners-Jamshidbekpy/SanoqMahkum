from typing import ClassVar

from django.db import migrations


def restore_prisonerstatus_translation_columns(apps, schema_editor):
    PrisonerStatus = apps.get_model("prisoners", "PrisonerStatus")
    table_name = PrisonerStatus._meta.db_table

    with schema_editor.connection.cursor() as cursor:
        existing_columns = {
            column.name
            for column in schema_editor.connection.introspection.get_table_description(
                cursor,
                table_name,
            )
        }

    for field_name in (
        "name_uz",
        "name_uz_cyrl",
        "name_ru",
        "additional_info_uz",
        "additional_info_uz_cyrl",
        "additional_info_ru",
    ):
        if field_name in existing_columns:
            continue
        schema_editor.add_field(PrisonerStatus, PrisonerStatus._meta.get_field(field_name))


class Migration(migrations.Migration):
    dependencies: ClassVar[list[tuple[str, str]]] = [
        ("prisoners", "0024_remove_prisonerstatus_additional_info_ru_and_more"),
    ]

    operations: ClassVar[list[migrations.operations.base.Operation]] = [
        migrations.RunPython(
            restore_prisonerstatus_translation_columns,
            migrations.RunPython.noop,
        ),
    ]
