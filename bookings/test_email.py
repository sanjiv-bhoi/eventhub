from django.contrib.auth import get_user_model
from events.models import Event, Category
from bookings.models import Booking
from django.utils import timezone
import datetime

def test_email():
    User = get_user_model()

    # create a quick organizer + attendee + event to book
    organizer = User.objects.create_user(email="org@test.com", password="pass1234", full_name="Test Organizer", role="ORGANIZER")
    attendee = User.objects.create_user(email="attendee@test.com", password="pass1234", full_name="Test Attendee", role="ATTENDEE")
    category = Category.objects.create(name="Music")

    event = Event.objects.create(
        organizer=organizer,
        category=category,
        title="Test Concert",
        description="A test event",
        location="Test Venue",
        date=timezone.now() + datetime.timedelta(days=7),
        price=25.00,
        capacity=100,
    )

    booking = Booking.objects.create(event=event, attendee=attendee, quantity=2, total_price=50.00)