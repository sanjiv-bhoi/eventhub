from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from events.models import Event
from .forms import BookingForm, CancelTicketsForm
from .models import Booking


@login_required
def create_booking(request, slug):
    event = get_object_or_404(Event, slug=slug)

    if request.user.is_organizer:
        messages.error(request, "Organizers can't book tickets. Log in as an attendee.")
        return redirect("events:event_detail", slug=slug)

    if event.date < timezone.now():
        messages.error(request, "This event has already taken place and can no longer be booked.")
        return redirect("events:event_detail", slug=slug)


    if request.method == "POST":
        form = BookingForm(request.POST, event=event)
        if form.is_valid():
            booking = form.save(commit=False)
            booking.event = event
            booking.attendee = request.user
            booking.total_price = event.price * booking.quantity
            booking.save()   # Triggers the post_save signal -> confirmation email
            messages.success(request, f"Booked {booking.quantity} ticket(s) for '{event.title}'!")
            return redirect("bookings:my_bookings")
        else:
            messages.error(request, "Please fix the errors below.")
    else:
        # Passed 'event' for future use
        # e.g. - if we want to show how many seats left
        form = BookingForm(event=event) 

    return render(request, "bookings/booking_form.html", {"form": form, "event": event})


@login_required
def my_bookings(request):
    if request.user.is_organizer:
        messages.info(request, "Organizers don't book tickets — this page is for attendees only.")
        referer = request.META.get("HTTP_REFERER")
        return redirect(referer or "events:event_list")

    bookings = (
        Booking.objects.filter(attendee=request.user)
        .select_related("event", "event__category")
        .order_by("-created_at")
    )
    return render(request, "bookings/my_bookings.html", {"bookings": bookings})


@login_required
def cancel_booking(request, pk):
    booking = get_object_or_404(Booking, pk=pk)

    if booking.attendee != request.user:
        messages.error(request, "You can only cancel your own bookings.")
        return redirect("bookings:my_bookings")

    if booking.status == Booking.Status.CANCELLED:
        messages.info(request, "This booking is already cancelled.")
        return redirect("bookings:my_bookings")

    if request.method == "POST":
        form = CancelTicketsForm(request.POST, booking=booking)
        if form.is_valid():
            cancel_qty = form.cleaned_data["cancel_quantity"]
            price_per_ticket = booking.total_price / booking.quantity # tickets not cancelled yet

            if cancel_qty == booking.quantity:
                # cancelling everything on this booking
                booking.status = Booking.Status.CANCELLED
                booking.save()
                messages.success(request, f"Cancelled all {cancel_qty} ticket(s).")
            else:
                # partial cancellation: shrink this booking, keep it CONFIRMED
                booking.quantity -= cancel_qty
                booking.total_price = price_per_ticket * booking.quantity
                booking.save()
                messages.success(request, f"Cancelled {cancel_qty} ticket(s). {booking.quantity} remain confirmed.")

            return redirect("bookings:my_bookings")
        else:
            messages.error(request, "Please fix the errors below.")
    else:
        form = CancelTicketsForm(booking=booking)

    return render(request, "bookings/booking_confirm_cancel.html", {"booking": booking, "form": form})