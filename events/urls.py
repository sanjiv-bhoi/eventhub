from django.urls import path

from . import views

app_name = "events"

urlpatterns = [
    path("", views.event_list, name="event_list"),
    path("dashboard/", views.organizer_dashboard, name="organizer_dashboard"),
    path("create/", views.event_create, name="event_create"),
    path("<slug:slug>/", views.event_detail, name="event_detail"),
    path("<slug:slug>/edit/", views.event_update, name="event_update"),
    path("<slug:slug>/delete/", views.event_delete, name="event_delete"),
    path("<slug:slug>/review/", views.add_review, name="add_review"),
    path("<slug:slug>/comment/", views.add_comment, name="add_comment"),
]