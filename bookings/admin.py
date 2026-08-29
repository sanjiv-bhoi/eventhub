from django.contrib import admin

from .models import Booking


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ["event", "attendee", "quantity", "total_price", "status", "created_at"]
    list_filter = ["status", "created_at"]
    search_fields = ["event__title", "attendee__full_name", "attendee__email"]
    autocomplete_fields = ["event", "attendee"]