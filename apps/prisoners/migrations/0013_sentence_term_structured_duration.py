from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("prisoners", "0012_alter_prisoner_passport_id"),
    ]

    operations = [
        migrations.RenameField(
            model_name="sentence_term",
            old_name="term",
            new_name="term_text",
        ),
        migrations.AddField(
            model_name="sentence_term",
            name="term_months",
            field=models.PositiveIntegerField(
                blank=True,
                help_text="Masalan: 6",
                null=True,
                verbose_name="Jazo muddati (oy)",
            ),
        ),
        migrations.AddField(
            model_name="sentence_term",
            name="term_days",
            field=models.PositiveIntegerField(
                blank=True,
                help_text="Masalan: 15",
                null=True,
                verbose_name="Jazo muddati (kun)",
            ),
        ),
        migrations.AlterField(
            model_name="sentence_term",
            name="term_text",
            field=models.CharField(
                blank=True,
                default="",
                max_length=255,
                verbose_name="Jazo muddati (matn)",
            ),
        ),
    ]
