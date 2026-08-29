from django.urls import path

from . import views

app_name = "bookings"

urlpatterns = [
    path("book/<slug:slug>/", views.create_booking, name="create_booking"),
    path("my-bookings/", views.my_bookings, name="my_bookings"),
    path("cancel/<int:pk>/", views.cancel_booking, name="cancel_booking"),
]