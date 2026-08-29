from django import forms
from django.contrib.auth.forms import UserCreationForm

from .models import CustomUser


class SignUpForm(UserCreationForm):
    class Meta:
        model = CustomUser
        fields = ["email", "full_name", "role"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Only let people sign up as Organizer or Attendee, not pick
        # anything weird — restrict the dropdown explicitly.
        self.fields["role"].choices = CustomUser.Role.choices


class ProfileUpdateForm(forms.ModelForm):
    class Meta:
        model = CustomUser
        fields = ["full_name", "phone", "bio", "avatar"]
        widgets = {
            "bio": forms.Textarea(attrs={"rows": 4}),
        }