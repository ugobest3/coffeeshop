# shop/backends.py
# Tells Django how to check a login. This version accepts a username OR an email.

from django.contrib.auth.backends import ModelBackend
from django.contrib.auth.models import User


class EmailOrUsernameBackend(ModelBackend):
    """Lets customers sign in with either their username or their email address."""

    def authenticate(self, request, username=None, password=None, **kwargs):
        if username is None:
            username = kwargs.get(User.USERNAME_FIELD)
        if username is None or password is None:
            return None

        # Try the username first, then the email address.
        user = (
            User.objects.filter(username__iexact=username).first()
            or User.objects.filter(email__iexact=username).first()
        )
        if user is None:
            User().set_password(password)  # do the same hashing work, so timing gives nothing away
            return None

        if user.check_password(password) and self.user_can_authenticate(user):
            return user
        return None