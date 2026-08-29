from django.conf import settings
from django.contrib.contenttypes.fields import GenericForeignKey, GenericRelation
from django.contrib.contenttypes.models import ContentType
from django.db import models
from django.urls import reverse
from django.utils.text import slugify
from django.utils import timezone
import uuid


class Category(models.Model):
    """A simple lookup table: Music, Tech, Sports, etc."""
    name = models.CharField(max_length=80, unique=True)
    slug = models.SlugField(max_length=90, unique=True, blank=True)

    class Meta:
        verbose_name_plural = "Categories"
        ordering = ["name"]

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class Event(models.Model):
    """The core model of the whole project."""
    organizer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="events",
    )
    category = models.ForeignKey(
        Category, on_delete=models.SET_NULL, null=True, related_name="events"
    )
    title = models.CharField(max_length=200)
    slug = models.SlugField(max_length=220, unique=True, blank=True)
    description = models.TextField()
    location = models.CharField(max_length=200)
    date = models.DateTimeField()
    price = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    capacity = models.PositiveIntegerField(default=50)
    image = models.ImageField(upload_to="events/", blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    # lets us call event.comments.all() even though Comment has no direct FK to Event
    comments = GenericRelation("events.Comment", related_query_name="event")

    class Meta:
        ordering = ["-date"]

    def save(self, *args, **kwargs):
        if not self.slug:
            base_slug = slugify(self.title)
            unique_slug = f"{base_slug}-{str(uuid.uuid4())[:4]}"
            while Event.objects.filter(slug=unique_slug).exists():
                unique_slug = f"{base_slug}-{str(uuid.uuid4())[:4]}"
            self.slug = unique_slug
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse("events:event_detail", kwargs={"slug": self.slug})

    @property
    def seats_taken(self):
        from bookings.models import Booking
        result = self.bookings.filter(status=Booking.Status.CONFIRMED).aggregate(
            total=models.Sum("quantity")
        )
        return result["total"] or 0

    @property
    def seats_left(self):
        return max(self.capacity - self.seats_taken, 0)

    @property
    def is_past(self):
        return self.date < timezone.now()

    def __str__(self):
        return self.title


class Review(models.Model):
    """A star rating + comment left by an attendee for an event."""
    event = models.ForeignKey(
        Event, on_delete=models.CASCADE, related_name="reviews"
    )
    attendee = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="reviews"
    )
    rating = models.PositiveSmallIntegerField()  # 1-5
    comment = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("event", "attendee")  # one review per attendee per event
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.rating}★ on {self.event.title} by {self.attendee.full_name}"


class Comment(models.Model):
    """
    A GENERIC model. Instead of using a hard FK, it attaches to
    ANY model via Django's ContentType framework.
    """
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="comments"
    )
    text = models.CharField(max_length=500)
    created_at = models.DateTimeField(auto_now_add=True)

    content_type = models.ForeignKey(ContentType, on_delete=models.CASCADE)
    object_id = models.PositiveIntegerField()
    content_object = GenericForeignKey("content_type", "object_id")

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.author.full_name}: {self.text[:40]}"