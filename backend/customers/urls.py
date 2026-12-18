from django.urls import path
from .views import ChallengeView, VerifyView, ChangeContact

urlpatterns = [
    path("auth/customer/challenges/", ChallengeView.as_view()),
    path("auth/customer/verify/", VerifyView.as_view()),
    path("me/contact/challenges/", ChangeContact.as_view(), {"step": "challenges"}),
    path("me/contact/verify/", ChangeContact.as_view(), {"step": "verify"}),
]
