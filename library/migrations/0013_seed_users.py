import json
from pathlib import Path
from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('library', '0012_alter_osfarequests_number'),
    ]

def seed_users(apps, schema_editor):
    User = apps.get_model('accounts', 'OsfaUser')
    
    fixture_file = Path(__file__).resolve().parent.parent / "fixtures" / "users.json"
    
    with open(fixture_file) as f:
        users = json.load(f)
        
    for entry in users:
        fields = entry["fields"]
        
        User.objects.get_or_create(
            username=fields["username"],
            defaults=fields,
        )

    operations = [
        migrations.RunPython(
            seed_users,
        )
    ]

