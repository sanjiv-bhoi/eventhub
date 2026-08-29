from django.contrib import admin
from django.contrib.contenttypes.admin import GenericTabularInline

from .models import Category, Comment, Event, Review


class ReviewInline(admin.TabularInline):
    """Lets an admin see/edit an event's reviews right on the Event page."""
    model = Review
    extra = 0
    readonly_fields = ["created_at"]


class CommentInline(GenericTabularInline):
    """Generic inline: works because Comment uses a GenericForeignKey."""
    model = Comment
    extra = 0
    readonly_fields = ["created_at"]


@admin.action(description="Mark selected events as sold out (capacity = current bookings)")
def mark_sold_out(modeladmin, request, queryset):
    for event in queryset:
        event.capacity = event.seats_taken
        event.save()


@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    list_display = ["title", "organizer", "category", "date", "price", "capacity", "seats_left"]
    list_filter = ["category", "date"]
    search_fields = ["title", "location", "description"]
    prepopulated_fields = {"slug": ("title",)}
    date_hierarchy = "date"
    inlines = [ReviewInline, CommentInline]
    actions = [mark_sold_out]
    autocomplete_fields = ["organizer"]

    @admin.display(description="Seats Available")
    def seats_left(self, obj):
        if obj.seats_left == 0:
            return "❌ Sold Out"
        return f"✅ {obj.seats_left}"


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ["name", "slug"]
    prepopulated_fields = {"slug": ("name",)}
    search_fields = ["name"]


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ["event", "attendee", "rating", "created_at"]
    list_filter = ["rating"]
    search_fields = ["event__title", "attendee__full_name"]


@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):
    list_display = ["author", "text", "content_type", "created_at"]
    list_filter = ["content_type"]
    search_fields = ["text"]