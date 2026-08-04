"""
Database model(s) for the accounts app.

WHAT THIS FILE DOES:
Defines the "User" table in the database. We extend Django's built-in
AbstractUser (which already handles username, password hashing, email,
is_active, etc.) and just add a few extra columns we need:
  - bio: short "about me" text shown on the profile page
  - avatar: profile picture
  - favorite_language: the language the user reviews code in the most
    (this gets updated automatically whenever they submit a review)
  - dark_mode: remembers the user's UI theme preference
"""

from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    bio = models.CharField(max_length=255, blank=True, default="")
    avatar = models.ImageField(upload_to="avatars/", blank=True, null=True)
    favorite_language = models.CharField(max_length=30, blank=True, default="")
    dark_mode = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.username
