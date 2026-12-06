from decimal import Decimal

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("classroom", "0012_exerciseattempt"),
    ]

    operations = [
        migrations.AddField(
            model_name="exerciseattempt",
            name="results",
            field=models.JSONField(default=dict, editable=False),
        ),
        migrations.AddField(
            model_name="exerciseattempt",
            name="earned_points",
            field=models.DecimalField(
                decimal_places=2,
                default=Decimal("0.00"),
                editable=False,
                max_digits=10,
            ),
        ),
        migrations.AddField(
            model_name="exerciseattempt",
            name="max_points",
            field=models.PositiveIntegerField(default=0, editable=False),
        ),
    ]
