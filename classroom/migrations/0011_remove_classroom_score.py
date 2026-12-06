from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('classroom', '0010_remove_exercise_classroom_and_more'),
    ]

    operations = [
        migrations.RemoveField(
            model_name='classroom',
            name='score',
        ),
    ]
