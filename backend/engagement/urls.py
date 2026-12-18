from django.urls import path

from . import views

urlpatterns = [
    path("products/<uuid:pk>/comments/", views.Comments.as_view()),
    path("comments/<uuid:pk>/report/", views.Flag.as_view()),
    path("products/<uuid:pk>/inquiries/", views.Start.as_view()),
    path("me/inquiries/", views.Inbox.as_view()),
    path("seller/inquiries/", views.Inbox.as_view(side="seller")),
    path("inquiries/<uuid:pk>/", views.Conversation.as_view()),
    path("inquiries/<uuid:pk>/read/", views.MarkRead.as_view()),
    path("inquiries/<uuid:pk>/replies/", views.Reply.as_view()),
]
