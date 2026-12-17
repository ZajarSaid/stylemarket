from django.urls import path

from . import views

urlpatterns = [
    path("auth/csrf/", views.Csrf.as_view()),
    path("auth/register/", views.RequestEmail.as_view()),
    path("auth/verify/", views.ConfirmEmail.as_view()),
    path("auth/login/", views.Login.as_view()),
    path("auth/refresh/", views.Refresh.as_view()),
    path("auth/logout/", views.Logout.as_view()),
    path("auth/password/reset/", views.RequestEmail.as_view(purpose="reset")),
    path("auth/password/reset/confirm/", views.ConfirmEmail.as_view(purpose="reset")),
    path("auth/password/change/", views.ChangePassword.as_view()),
    path("me/", views.Me.as_view()),
    path("admin/users/<uuid:user_id>/", views.AccountStatus.as_view()),
]
