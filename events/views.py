from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Avg, Count, Q, Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from bookings.models import Booking
from .forms import CommentForm, EventForm, ReviewForm
from .models import Category, Comment, Event


def event_list(request):
    events = Event.objects.select_related("organizer", "category")

    events = events.annotate(
        avg_rating=Avg("reviews__rating"),
        review_count=Count("reviews", distinct=True),
    )

    # ---- Search ----
    query = request.GET.get("q", "").strip()
    if query:
        events = events.filter(
            Q(title__icontains=query)
            | Q(description__icontains=query)
            | Q(location__icontains=query)
        )

    # ---- Filters ----
    category_slug = request.GET.get("category", "")
    if category_slug:
        events = events.filter(category__slug=category_slug)

    show_upcoming_only = request.GET.get("upcoming") == "1"
    if show_upcoming_only:
        events = events.filter(date__gte=timezone.now())

    # ---- Sorting ----
    sort = request.GET.get("sort", "-date")
    allowed_sorts = ["date", "-date", "price", "-price", "-avg_rating"]
    if sort in allowed_sorts:
        events = events.order_by(sort)

    # ---- Pagination (topic 8) ----
    paginator = Paginator(events, settings.EVENTS_PER_PAGE)  # 6 events per page
    page_number = request.GET.get("page")
    page_obj = paginator.get_page(page_number) # Returns 1 if page_number = None

    context = {
        "page_obj": page_obj,
        "query": query,
        "categories": Category.objects.all(),
        "selected_category": category_slug,
        "show_upcoming_only": show_upcoming_only,
        "sort": sort,
    }
    return render(request, "events/event_list.html", context)


def event_detail(request, slug):
    event = get_object_or_404(
        Event.objects.select_related("organizer", "category").annotate(
            avg_rating=Avg("reviews__rating"),
        ),
        slug=slug,
    )
    reviews = event.reviews.select_related("attendee").all()
    comments = event.comments.select_related("author").all()

    review_form = ReviewForm()
    comment_form = CommentForm()

    user_ticket_count = 0
    if request.user.is_authenticated:
        user_ticket_count = event.bookings.filter(
            attendee=request.user, status=Booking.Status.CONFIRMED
        ).aggregate(total=Sum('quantity'))['total'] or 0

    context = {
        "event": event,
        "reviews": reviews,
        "comments": comments,
        "review_form": review_form,
        "comment_form": comment_form,
        "user_ticket_count": user_ticket_count,
    }
    return render(request, "events/event_detail.html", context)


@login_required
def event_create(request):
    if not request.user.is_organizer:
        messages.error(request, "Only organizers can create events.")
        return redirect("events:event_list")

    if request.method == "POST":
        form = EventForm(request.POST, request.FILES)
        if form.is_valid():
            event = form.save(commit=False)  # don't hit the DB yet
            event.organizer = request.user   # attach the logged-in organizer
            event.save()
            messages.success(request, f"'{event.title}' was created successfully!")
            return redirect("events:event_detail", slug=event.slug)
        else:
            messages.error(request, "Please fix the errors below.")
    else:
        form = EventForm()

    return render(request, "events/event_form.html", {"form": form, "action": "Create"})


@login_required
def event_update(request, slug):
    event = get_object_or_404(Event, slug=slug)

    if event.organizer != request.user:
        messages.error(request, "You can only edit your own events.")
        return redirect("events:event_detail", slug=event.slug)

    if request.method == "POST":
        form = EventForm(request.POST, request.FILES, instance=event)
        if form.is_valid():
            form.save()
            messages.success(request, f"'{event.title}' was updated successfully!")
            return redirect("events:event_detail", slug=event.slug)
        else:
            messages.error(request, "Please fix the errors below.")
    else:
        form = EventForm(instance=event)

    return render(request, "events/event_form.html", {"form": form, "action": "Update", "event": event})


@login_required
def event_delete(request, slug):
    event = get_object_or_404(Event, slug=slug)

    if event.organizer != request.user:
        messages.error(request, "You can only delete your own events.")
        return redirect("events:event_detail", slug=event.slug)

    if request.method == "POST":
        title = event.title
        event.delete()
        messages.success(request, f"'{title}' was deleted.")
        return redirect("events:event_list")

    return render(request, "events/event_confirm_delete.html", {"event": event})


@login_required
def add_review(request, slug):
    event = get_object_or_404(Event, slug=slug)
    if request.method == "POST":
        form = ReviewForm(request.POST)
        if form.is_valid():
            review, created = event.reviews.update_or_create(
                attendee=request.user,
                defaults={"rating": form.cleaned_data["rating"], "comment": form.cleaned_data["comment"]},
            )
            messages.success(request, "Your review was submitted!" if created else "Your review was updated!")
        else:
            messages.error(request, "Please provide a valid rating.")
    return redirect("events:event_detail", slug=slug)


@login_required
def add_comment(request, slug):
    event = get_object_or_404(Event, slug=slug)
    if request.method == "POST":
        form = CommentForm(request.POST)
        if form.is_valid():
            comment = form.save(commit=False)
            comment.author = request.user
            comment.content_object = event
            comment.save()
            messages.success(request, "Comment added!")
    return redirect("events:event_detail", slug=slug)


@login_required
def organizer_dashboard(request):
    if not request.user.is_organizer:
        messages.error(request, "Only organizers can view this page.")
        return redirect("events:event_list")

    # each of MY events, annotated
    # with how many tickets sold and how much revenue it generated.
    my_events = (
        Event.objects.filter(organizer=request.user)
        .annotate(
            tickets_sold=Sum(
                "bookings__quantity",
                filter=Q(bookings__status=Booking.Status.CONFIRMED),
            ),
            revenue=Sum(
                "bookings__total_price",
                filter=Q(bookings__status=Booking.Status.CONFIRMED),
            ),
            avg_rating=Avg("reviews__rating"),
        )
        .order_by("-date")
    )

    # Overall totals across ALL my events, in one aggregate query
    totals = Booking.objects.filter(
        event__organizer=request.user, status=Booking.Status.CONFIRMED
    ).aggregate(
        total_revenue=Sum("total_price"),
        total_tickets=Sum("quantity"),
    )

    context = {
        "my_events": my_events,
        "total_revenue": totals["total_revenue"] or 0,
        "total_tickets": totals["total_tickets"] or 0,
    }
    return render(request, "events/organizer_dashboard.html", context)