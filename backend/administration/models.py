from django.db import models


class ProductHold(models.Model):
    product = models.OneToOneField("catalog.Product", primary_key=True, on_delete=models.CASCADE)


class PlatformSettings(models.Model):
    badges = models.BooleanField(default=False)
    reviews = models.BooleanField(default=False)
    location_filter = models.BooleanField(default=True)
    rating_filter = models.BooleanField(default=True)

    class Meta:
        permissions = [
            ("verify_store", "Manage seller verification badges"),
            ("review_ratings", "Moderate customer reviews"),
            ("manage_categories", "Manage catalog categories"),
            ("view_history", "Read administration activity"),
            ("manage_status", "Activate or deactivate non-staff accounts"),
            ("moderate_catalog", "Suspend stores and moderate products"),
            ("moderate_comments", "Review comments and reports"),
            ("view_statistics", "View platform statistics"),
        ]

    @classmethod
    def rating_enabled(cls):
        return not cls.objects.filter(pk=1, rating_filter=False).exists()
