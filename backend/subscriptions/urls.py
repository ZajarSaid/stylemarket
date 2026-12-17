from django.urls import path

from . import views

urlpatterns = [
    path("me/follows/", views.Following.as_view()),
    path("me/follows/<slug:slug>/", views.Membership.as_view()),
]
