from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render

from .forms import SignUpForm, ProfileUpdateForm


def signup_view(request):
    if request.user.is_authenticated:
        return redirect("events:event_list")

    if request.method == "POST":
        form = SignUpForm(request.POST)
        if form.is_valid():
            user = form.save()   # UserCreationForm.save() hashes the password for us. Joining email is sent.
            login(request, user)  # log them in immediately after signup
            messages.success(request, f"Welcome to EventHub, {user.full_name}!")
            return redirect("events:event_list")
        else:
            messages.error(request, "Please fix the errors below.")
    else:
        form = SignUpForm()

    return render(request, "accounts/signup.html", {"form": form})


def login_view(request):
    if request.user.is_authenticated:
        return redirect("events:event_list")

    if request.method == "POST":
        email = request.POST.get("email")
        password = request.POST.get("password")
        user = authenticate(request, username=email, password=password)
        if user is not None:
            login(request, user)
            messages.success(request, f"Welcome back, {user.full_name}!")
            next_url = request.GET.get("next", "events:event_list")
            return redirect(next_url)
        else:
            messages.error(request, "Invalid email or password.")

    return render(request, "accounts/login.html")


@login_required
def logout_view(request):
    logout(request)
    messages.info(request, "You've been logged out.")
    return redirect("accounts:login")


@login_required
def profile_view(request):
    # own bookings, own events (if organizer) — useful dashboard for the user
    bookings = request.user.bookings.select_related("event").order_by("-created_at")
    context = {"bookings": bookings}
    if request.user.is_organizer:
        context["my_events"] = request.user.events.all().order_by("-date")
    return render(request, "accounts/profile.html", context)


@login_required
def profile_edit_view(request):
    if request.method == "POST":
        form = ProfileUpdateForm(request.POST, request.FILES, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, "Your profile was updated successfully!")
            return redirect("accounts:profile")
        else:
            messages.error(request, "Please fix the errors below.")
    else:
        form = ProfileUpdateForm(instance=request.user)

    return render(request, "accounts/profile_edit.html", {"form": form})