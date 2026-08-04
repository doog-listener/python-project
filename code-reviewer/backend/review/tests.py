"""
Unit tests for the review app.
Run with: python manage.py test review

IMPORTANT: We NEVER call the real AI API in tests (that would cost money and
be slow/flaky). Instead we "mock" (fake) review.services.ai_service.get_ai_review
so tests run instantly and deterministically.
"""
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from .models import Review, FavoriteLanguage

User = get_user_model()

FAKE_AI_RESULT = {
    "ai_response": "## 1. Code Summary\nPrints hello world.\n\nRATING: 9/10",
    "score": 9.0,
    "refactored_code": "print('Hello, World!')",
    "ai_confidence": 85.5,
    "provider": "gemini",
    "duration_seconds": 1.2,
}


class ReviewCreateTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="coder", password="StrongPass123!")
        self.client.force_authenticate(user=self.user)

    @patch("review.views.get_ai_review", return_value=FAKE_AI_RESULT)
    def test_submit_review_creates_record(self, mock_ai):
        url = reverse("api-review-create")
        response = self.client.post(url, {"language": "python", "code": "print('hi')"})
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Review.objects.count(), 1)
        self.assertEqual(response.data["score"], 9.0)
        mock_ai.assert_called_once()

    def test_submit_review_rejects_empty_code(self):
        url = reverse("api-review-create")
        response = self.client.post(url, {"language": "python", "code": ""})
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    @patch("review.views.get_ai_review", return_value=FAKE_AI_RESULT)
    def test_submit_review_updates_favorite_language(self, mock_ai):
        url = reverse("api-review-create")
        self.client.post(url, {"language": "python", "code": "print('hi')"})
        self.client.post(url, {"language": "python", "code": "print('hi again')"})
        fav = FavoriteLanguage.objects.get(user=self.user, language="python")
        self.assertEqual(fav.usage_count, 2)

    def test_submit_review_requires_auth(self):
        self.client.force_authenticate(user=None)
        url = reverse("api-review-create")
        response = self.client.post(url, {"language": "python", "code": "print('hi')"})
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)


class ReviewHistoryTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="historyuser", password="StrongPass123!")
        self.other_user = User.objects.create_user(username="otheruser", password="StrongPass123!")
        self.client.force_authenticate(user=self.user)
        Review.objects.create(user=self.user, language="python", original_code="x=1", score=7)
        Review.objects.create(user=self.other_user, language="java", original_code="y=2", score=5)

    def test_history_only_shows_own_reviews(self):
        response = self.client.get(reverse("api-history"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)

    def test_delete_review(self):
        review = Review.objects.get(user=self.user)
        url = reverse("api-history-detail", args=[review.id])
        response = self.client.delete(url)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Review.objects.filter(id=review.id).exists())

    def test_cannot_delete_other_users_review(self):
        other_review = Review.objects.get(user=self.other_user)
        url = reverse("api-history-detail", args=[other_review.id])
        response = self.client.delete(url)
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
