"""
Serializers for the review app.
"""
from rest_framework import serializers
from .models import Review, FavoriteLanguage, LANGUAGE_CHOICES


class ReviewCreateSerializer(serializers.Serializer):
    """
    Validates the input when a user submits code for review.
    (This is a plain Serializer, not a ModelSerializer, because the AI
    response fields are filled in by the view/service -- not by the user.)
    """
    language = serializers.ChoiceField(choices=LANGUAGE_CHOICES)
    code = serializers.CharField(min_length=5, max_length=20000, trim_whitespace=False)

    def validate_code(self, value):
        if not value.strip():
            raise serializers.ValidationError("Code cannot be empty.")
        return value


class ReviewListSerializer(serializers.ModelSerializer):
    """Lightweight representation used in the paginated history list."""

    class Meta:
        model = Review
        fields = ("id", "title", "language", "score", "ai_confidence", "created_at")


class ReviewDetailSerializer(serializers.ModelSerializer):
    """Full representation used when viewing a single review."""

    class Meta:
        model = Review
        fields = (
            "id", "title", "language", "original_code", "ai_response",
            "refactored_code", "score", "ai_confidence", "created_at",
        )


class FavoriteLanguageSerializer(serializers.ModelSerializer):
    class Meta:
        model = FavoriteLanguage
        fields = ("language", "usage_count", "last_used")
