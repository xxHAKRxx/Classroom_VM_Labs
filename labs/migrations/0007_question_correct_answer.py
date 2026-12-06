from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("labs", "0006_lab_max_attempts"),
    ]

    operations = [
        migrations.AddField(
            model_name="question",
            name="correct_answer",
            field=models.TextField(
                default="",
                help_text="Expected answer; compared after trimming surrounding whitespace.",
            ),
            preserve_default=False,
        ),
    ]
