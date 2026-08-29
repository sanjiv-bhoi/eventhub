from django.core.mail import send_mail
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.utils import timezone

from .models import Booking


@receiver(post_save, sender=Booking)
def send_booking_confirmation_email(sender, instance, created, **kwargs):
    """
    Runs AUTOMATICALLY every time a Booking is saved.
    We only email once, right when the booking is made.
    """
    if not created:
        return

    local_date_time = timezone.localtime(instance.event.date) # Converts UTC -> settings.TIME_ZONE

    subject = f"Your booking for '{instance.event.title}' is confirmed!"
    message = (
        f"Hi {instance.attendee.full_name},\n\n"
        f"Your booking is confirmed:\n"
        f"  Event: {instance.event.title}\n"
        f"  Date: {local_date_time:%d %b %Y, %I:%M %p}\n"
        f"  Location: {instance.event.location}\n"
        f"  Ticket(s): {instance.quantity}\n"
        f"  Total paid: ${instance.total_price}\n\n"
        f"See you there!\n- EventHub"
    )
    send_mail(
        subject,
        message,
        None,  # falls back to DEFAULT_FROM_EMAIL
        [instance.attendee.email], # Recipent list
        fail_silently=True,
    )