from django.urls import path

from . import public, views

urlpatterns = [
    path("categories/", public.Categories.as_view()),
    path("store-filters/", public.StoreFilters.as_view()),
    path("stores/", public.Stores.as_view()),
    path("stores/<slug:slug>/", public.StorePage.as_view()),
    path("products/", public.Products.as_view()),
    path("products/<uuid:pk>/", public.ProductPage.as_view()),
    path("media/<uuid:pk>/", public.PublicPhoto.as_view()),
    path("seller/categories/", views.Categories.as_view()),
    path("seller/products/", views.Products.as_view()),
    path("seller/products/<uuid:pk>/", views.Detail.as_view()),
    path("seller/products/<uuid:pk>/variants/<uuid:variant_id>/", views.Option.as_view()),
    path("seller/products/<uuid:pk>/publish/", views.Transition.as_view(), {"action": "publish"}),
    path("seller/products/<uuid:pk>/archive/", views.Transition.as_view(), {"action": "archive"}),
    path("seller/collections/", views.Collections.as_view()),
    path("seller/collections/<uuid:pk>/", views.CollectionDetail.as_view()),
]
