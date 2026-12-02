# shop/forms.py
# Forms for creating customer accounts.

from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User


class SignUpForm(UserCreationForm):
    # Django's default form has no email field, so we add one.
    email = forms.EmailField(required=True)

    class Meta:
        model = User
        fields = ("username", "email", "password1", "password2")


    def clean_email(self):
        """Refuse an email that is already registered, and normalise its case."""
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError(
                "An account with this email already exists. Try signing in, or reset your password."
            )
        return email