import json
from pathlib import Path
from django.db import migrations


def seed_users(apps, schema_editor):
    User = apps.get_model('library', 'OsfaUser')
    Department = apps.get_model('library', 'OsfaDepartment')

    fixture_file = Path(__file__).resolve().parent / "fixtures" / "users.json"
    for encoding in ('utf-16', 'utf-8-sig', 'utf-8'):
        try:
            with open(fixture_file, encoding=encoding) as f:
                users = json.load(f)
            break
        except UnicodeDecodeError:
            continue
    else:
        with open(fixture_file, encoding='utf-8', errors='replace') as f:
            users = json.load(f)

    for entry in users:
        fields = entry.get("fields", {})
        username = fields.get("username")
        if not username:
            continue

        safe_fields = dict(fields)
        safe_fields.pop('groups', None)
        safe_fields.pop('user_permissions', None)

        department_id = safe_fields.pop('department', None)
        if department_id is not None:
            department = Department.objects.filter(pk=department_id).first()
            if department is not None:
                safe_fields['department'] = department

        User.objects.update_or_create(
            username=username,
            defaults=safe_fields,
        )


class Migration(migrations.Migration):

    dependencies = [
        ('library', '0012_alter_osfarequests_number'),
    ]

    operations = [
        migrations.RunPython(seed_users, migrations.RunPython.noop),
    ]

