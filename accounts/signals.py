from django.core.mail import send_mail
from django.db.models.signals import post_save
from django.dispatch import receiver

from .models import CustomUser


@receiver(post_save, sender=CustomUser)
def send_welcome_email(sender, instance, created, **kwargs):
    """Fires once, right after a brand-new user is created."""
    if not created:
        return

    role_label = instance.get_role_display()
    article = "an" if role_label[0].upper() in "AEIOU" else "a"
    subject="Welcome to EventHub!"
    message=(
        f"Hi {instance.full_name},\n\n"
        f"Thanks for joining EventHub as {article} {role_label}\n\n"
        "- Team EventHub"
    )
    send_mail(
        subject,
        message,
        None,  # falls back to DEFAULT_FROM_EMAIL
        [instance.email], # Recipent list
        fail_silently=True,
    )