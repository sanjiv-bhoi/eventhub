from django import forms

from .models import Booking


class BookingForm(forms.ModelForm):
    class Meta:
        model = Booking
        fields = ["quantity"]

    def __init__(self, *args, event=None, **kwargs):
        # We pass the event in from the view so we can validate against
        # its seats_left — the form needs to know which event it's for.
        self.event = event
        super().__init__(*args, **kwargs)

    def clean_quantity(self):
        quantity = self.cleaned_data["quantity"]
        if quantity <= 0:
            raise forms.ValidationError("You must book at least 1 ticket.")
        if self.event and quantity > self.event.seats_left:
            raise forms.ValidationError(
                f"Only {self.event.seats_left} seats left for this event."
            )
        return quantity


class CancelTicketsForm(forms.Form):
    cancel_quantity = forms.IntegerField(min_value=1, initial=1, label="Number of tickets to cancel")

    def __init__(self, *args, booking=None, **kwargs):
        self.booking = booking
        super().__init__(*args, **kwargs)

    def clean_cancel_quantity(self):
        cancel_quantity = self.cleaned_data["cancel_quantity"]
        if self.booking and cancel_quantity > self.booking.quantity:
            raise forms.ValidationError(
                f"You only have {self.booking.quantity} ticket(s) on this booking."
            )
        return cancel_quantity