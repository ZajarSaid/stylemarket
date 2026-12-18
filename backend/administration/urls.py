from django.urls import path

from . import views, tools

urlpatterns = [
    path("admin/categories/", tools.Categories.as_view()),
    path("admin/categories/<uuid:pk>/", tools.CategoryDetail.as_view()),
    path("admin/users/<uuid:pk>/profile/", tools.Profile.as_view()),
    path("admin/profile/", tools.MyProfile.as_view()),
    path("admin/activity/", tools.Activity.as_view()),
    path("admin/history/", tools.History.as_view()),
    path("settings/", views.PublicSettings.as_view()),
    path("admin/settings/", views.Settings.as_view()),
    path("admin/statistics/", views.Statistics.as_view()),
    path("admin/users/", views.Users.as_view()),
]
for section in ("stores", "products", "comments"):
    options = {"section": section}
    if section == "comments":
        options["permission"] = "moderate_comments"
    urlpatterns += [
        path(f"admin/{section}/", views.Queue.as_view(**options)),
        path(f"admin/{section}/<uuid:pk>/", views.Moderate.as_view(**options)),
    ]
