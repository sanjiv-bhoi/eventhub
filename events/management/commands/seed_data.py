import random
from datetime import timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone
from faker import Faker # type: ignore (This comment is used to suppress the import warning.)

from accounts.models import CustomUser
from bookings.models import Booking
from events.models import Category, Comment, Event, Review

fake = Faker()

CATEGORY_NAMES = ["Music", "Tech", "Sports", "Food & Drink", "Arts", "Business", "Health"]


class Command(BaseCommand):
    help = "Seeds the database with fake organizers, attendees, events, reviews, comments, and bookings."

    def add_arguments(self, parser):
        parser.add_argument("--events", type=int, default=40, help="Number of events to create")

    def handle(self, *args, **options):
        num_events = options["events"]

        self.stdout.write("Clearing old data...")
        Booking.objects.all().delete()
        Review.objects.all().delete()
        Comment.objects.all().delete()
        Event.objects.all().delete()
        Category.objects.all().delete()
        CustomUser.objects.exclude(is_superuser=True).delete()

        # ---- Categories ----
        categories = [Category.objects.create(name=name) for name in CATEGORY_NAMES]
        self.stdout.write(self.style.SUCCESS(f"Created {len(categories)} categories"))

        # ---- Organizers ----
        organizers = []
        for _ in range(8):
            organizers.append(
                CustomUser.objects.create_user(
                    email=fake.unique.email(),
                    password="testpass123",
                    full_name=fake.name(),
                    role=CustomUser.Role.ORGANIZER,
                )
            )
        self.stdout.write(self.style.SUCCESS(f"Created {len(organizers)} organizers"))

        # ---- Attendees ----
        attendees = []
        for _ in range(30):
            attendees.append(
                CustomUser.objects.create_user(
                    email=fake.unique.email(),
                    password="testpass123",
                    full_name=fake.name(),
                    role=CustomUser.Role.ATTENDEE,
                )
            )
        self.stdout.write(self.style.SUCCESS(f"Created {len(attendees)} attendees"))

        # ---- Events ----
        events = []
        for _ in range(num_events):
            event_date = timezone.now() + timedelta(days=random.randint(-10, 90))
            event = Event.objects.create(
                organizer=random.choice(organizers),
                category=random.choice(categories),
                title=fake.catch_phrase(),
                description=fake.paragraph(nb_sentences=5),
                location=f"{fake.city()}, {fake.country()}",
                date=event_date,
                price=random.choice([0, 49, 79, 99, 129, 199, 999]),
                capacity=random.randint(20, 200),
            )
            events.append(event)
        self.stdout.write(self.style.SUCCESS(f"Created {len(events)} events"))

        # ---- Reviews ----
        review_count = 0
        for event in events:
            reviewers = random.sample(attendees, k=random.randint(0, 6))
            for attendee in reviewers:
                Review.objects.create(
                    event=event,
                    attendee=attendee,
                    rating=random.randint(1, 5),
                    comment=fake.sentence(),
                )
                review_count += 1
        self.stdout.write(self.style.SUCCESS(f"Created {review_count} reviews"))

        # ---- Comments (generic model in action) ----
        comment_count = 0
        for event in events:
            commenters = random.sample(attendees, k=random.randint(0, 4))
            for attendee in commenters:
                Comment.objects.create(
                    author=attendee,
                    text=fake.sentence(),
                    content_object=event,   # <-- this is the generic relation at work
                )
                comment_count += 1
        self.stdout.write(self.style.SUCCESS(f"Created {comment_count} comments"))

        # ---- Bookings ----
        booking_count = 0
        for event in events:
            bookers = random.sample(attendees, k=random.randint(0, 10))
            for attendee in bookers:
                quantity = random.randint(1, 4)
                Booking.objects.create(
                    event=event,
                    attendee=attendee,
                    quantity=quantity,
                    total_price=event.price * quantity,
                    status=random.choice(
                        [Booking.Status.CONFIRMED, Booking.Status.CONFIRMED, Booking.Status.CANCELLED] # Probability = 2:1
                    ),
                )
                booking_count += 1
        self.stdout.write(self.style.SUCCESS(f"Created {booking_count} bookings"))

        self.stdout.write(self.style.SUCCESS("\nSeeding complete!"))