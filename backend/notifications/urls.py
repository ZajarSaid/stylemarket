from django.urls import path
from .views import Preferences, Unsubscribe

urlpatterns = [
    path("me/consents/", Preferences.as_view()),
    path("me/consents/<str:purpose>/", Preferences.as_view()),
    path("me/follows/<slug:slug>/alerts/<str:purpose>/", Preferences.as_view()),
    path("unsubscribe/", Unsubscribe.as_view()),
]
