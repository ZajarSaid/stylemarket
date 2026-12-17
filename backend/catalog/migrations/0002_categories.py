from django.db import migrations
from django.utils.text import slugify


def add_categories(apps, schema_editor):
    categories = apps.get_model("catalog", "Category").objects.using(schema_editor.connection.alias)
    for name in ("Shirts", "Trousers", "Dresses", "Bags", "Jackets", "Knitwear", "Footwear", "Accessories"):
        categories.get_or_create(slug=slugify(name), defaults={"name": name})


class Migration(migrations.Migration):
    dependencies = [("catalog", "0001_initial")]
    operations = [migrations.RunPython(add_categories, migrations.RunPython.noop)]
