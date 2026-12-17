from django.db import migrations


def seed_roles(apps, schema_editor):
    groups = apps.get_model("auth", "Group").objects.using(schema_editor.connection.alias)
    for name in ("applicant", "seller", "customer", "administrator"):
        groups.get_or_create(name=name)


class Migration(migrations.Migration):
    dependencies = [("accounts", "0002_access")]
    operations = [migrations.RunPython(seed_roles, migrations.RunPython.noop)]
