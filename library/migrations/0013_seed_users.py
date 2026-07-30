import json
from pathlib import Path
from django.db import migrations


def seed_users(apps, schema_editor):
    User = apps.get_model('library', 'OsfaUser')

    fixture_file = Path(__file__).resolve().parent / "fixtures" / "users.json"
    with open(fixture_file, encoding='utf-8') as f:
        users = json.load(f)

    for entry in users:
        fields = entry.get("fields", {})
        username = fields.get("username")
        if not username:
            continue

        User.objects.update_or_create(
            username=username,
            defaults=fields,
        )


class Migration(migrations.Migration):

    dependencies = [
        ('library', '0012_alter_osfarequests_number'),
    ]

    operations = [
        migrations.RunPython(seed_users, migrations.RunPython.noop),
    ]

