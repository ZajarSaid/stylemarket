from pathlib import Path
from uuid import NAMESPACE_DNS, uuid5

from django.core.files.base import ContentFile

from accounts.models import User
from stores.models import Media, Store
from stores.services import create_store
from .models import Category
from .services import save_collection, save_product, transition


SAMPLES = (
    ("Linen button-down shirt", "Navy", "shirts", 45000),
    ("Tailored everyday blazer", "Lilac", "jackets", 89000),
    ("Cable knit sweater", "Ivory", "knitwear", 54000),
    ("Wide-leg trousers", "Sand", "trousers", 65000),
    ("Straight-leg jeans", "Blue", "trousers", 58000),
    ("Tapered chinos", "Charcoal", "trousers", 48000),
    ("Leather low-top sneakers", "White", "footwear", 99000),
    ("Classic loafers", "Tan", "footwear", 85000),
    ("Strappy leather sandals", "Brown", "footwear", 39000),
)


def create_demo_stores(accounts):
    created = 0
    for index, (email, alias, role) in enumerate(accounts):
        if role != "seller":
            continue
        owner = User.objects.get(pk=uuid5(NAMESPACE_DNS, email))
        if (not owner.is_active or not owner.groups.filter(name="seller").exists()
                or Store.objects.filter(owner=owner).exists()):
            continue
        store = create_store(owner, alias)
        created += 1
        ids = []
        for i in range(index * 3, index * 3 + 3):
            title, color, category, price = SAMPLES[i]
            path = Path(__file__).parent / "demo" / f"{i}.jpg"
            photo = Media.objects.create(store=store, alt=f"{color} {title}",
                                         file=ContentFile(path.read_bytes(), name=path.name))
            sizes = ("39", "40", "41") if category == "footwear" else ("S", "M", "L")
            product = save_product(store, {
                "title": title, "price": price, "category": Category.objects.get(slug=category),
                "description": f"{title} in {color.lower()} from {alias}.",
                "image_ids": [photo.pk],
                "variants": [{"size": size, "color": color, "available": i % 3 != 1}
                             for size in sizes],
            })
            if i % 3 != 2:
                transition(store, product.pk, "publish")
                ids.append(product.pk)
        save_collection(store, {"name": "New arrivals", "product_ids": ids})
    return created
