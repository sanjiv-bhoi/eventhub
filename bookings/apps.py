from django.apps import AppConfig


class BookingsConfig(AppConfig):
    name = 'bookings'

    def ready(self):
        # Imports the signals when the app is ready
        import bookings.signals