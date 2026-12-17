from django.urls import path

from . import views

urlpatterns = [
    path("seller-applications/", views.ApplyView.as_view()),
    path("me/seller-application/", views.MyApplication.as_view()),
    path("admin/applications/", views.Applications.as_view()),
    path("admin/applications/<uuid:pk>/decision/", views.Review.as_view()),
    path("seller/store/", views.Profile.as_view()),
    path("seller/media/", views.Upload.as_view()),
    path("seller/media/<uuid:pk>/", views.Photo.as_view()),
]
