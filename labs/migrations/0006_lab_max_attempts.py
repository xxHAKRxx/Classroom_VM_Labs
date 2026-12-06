import django.core.validators
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("labs", "0005_lab_current_points_lab_due_date_lab_max_points"),
    ]

    operations = [
        migrations.AddField(
            model_name="lab",
            name="max_attempts",
            field=models.PositiveIntegerField(
                blank=True,
                help_text="Maximum exercise attempts per student. Leave blank for unlimited attempts.",
                null=True,
                validators=[django.core.validators.MinValueValidator(1)],
            ),
        ),
    ]
