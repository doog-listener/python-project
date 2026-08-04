"""
Database models for the review app.

WHAT THIS FILE DOES:
Defines two database tables:

1. Review
   Stores every code review a user has ever submitted: the code they pasted,
   which language it was, the AI's full response, and a numeric score
   (0-10) extracted from that response. This is what powers "History".

2. FavoriteLanguage
   A small helper table that counts how many times each user has submitted
   code in each language. We use this to show "Your favorite language" on
   the dashboard without recalculating it from scratch every time.
"""

from django.conf import settings
from django.db import models


LANGUAGE_CHOICES = [
    ("python", "Python"),
    ("c", "C"),
    ("cpp", "C++"),
    ("java", "Java"),
    ("javascript", "JavaScript"),
    ("typescript", "TypeScript"),
    ("go", "Go"),
    ("rust", "Rust"),
    ("php", "PHP"),
    ("csharp", "C#"),
    ("kotlin", "Kotlin"),
    ("swift", "Swift"),
]


class Review(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="reviews"
    )
    language = models.CharField(max_length=20, choices=LANGUAGE_CHOICES)
    original_code = models.TextField()
    ai_response = models.TextField(blank=True, default="")  # full markdown response from the AI
    refactored_code = models.TextField(blank=True, default="")  # extracted refactored snippet
    score = models.FloatField(default=0)  # overall rating out of 10, parsed from ai_response
    ai_confidence = models.FloatField(default=0)  # how "sure" the model output looked (0-100)
    title = models.CharField(max_length=120, blank=True, default="")  # short auto-generated title
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["user", "-created_at"]),
            models.Index(fields=["language"]),
        ]

    def __str__(self):
        return f"{self.user.username} - {self.language} - {self.created_at:%Y-%m-%d}"


class FavoriteLanguage(models.Model):
    """One row per (user, language) pair, tracking how often it's used."""
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="favorite_languages"
    )
    language = models.CharField(max_length=20, choices=LANGUAGE_CHOICES)
    usage_count = models.PositiveIntegerField(default=0)
    last_used = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ("user", "language")
        ordering = ["-usage_count"]

    def __str__(self):
        return f"{self.user.username} - {self.language} ({self.usage_count})"
