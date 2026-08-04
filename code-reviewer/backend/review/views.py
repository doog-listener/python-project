"""
Views for the review app.

WHAT THIS FILE DOES:
1. ReviewCreateView   -> POST /api/review/         submit code, get an AI review back
2. ReviewHistoryView  -> GET  /api/history/         paginated + searchable list of past reviews
3. ReviewDetailView   -> GET/DELETE /api/history/<id>/   view or delete one review
4. DashboardStatsView -> GET  /api/dashboard/        stats for the dashboard cards
5. Page views that render the HTML templates (dashboard, review, history, history detail)
"""

import logging

from django.db.models import Avg, Count
from django.shortcuts import render
from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.filters import SearchFilter, OrderingFilter
from django_filters.rest_framework import DjangoFilterBackend

from .models import Review, FavoriteLanguage
from .serializers import (
    ReviewCreateSerializer, ReviewListSerializer, ReviewDetailSerializer,
)
from .services.ai_service import get_ai_review, AIServiceError

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# API VIEWS
# ---------------------------------------------------------------------------

class ReviewCreateView(APIView):
    """
    POST /api/review/
    Body: { "language": "python", "code": "print('hi')" }

    Flow:
      1. Validate input (language must be supported, code can't be empty).
      2. Send the code to the AI provider (OpenAI or Gemini).
      3. Save the full result as a Review row.
      4. Bump the user's FavoriteLanguage usage counter.
      5. Return the saved review as JSON.
    """
    permission_classes = [permissions.IsAuthenticated]
    throttle_scope = "review"

    def post(self, request):
        serializer = ReviewCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        language = serializer.validated_data["language"]
        code = serializer.validated_data["code"]

        try:
            result = get_ai_review(language, code)
        except AIServiceError as exc:
            logger.error("AI review failed for user=%s language=%s: %s", request.user, language, exc)
            return Response(
                {"error": "The AI service is currently unavailable. Please try again shortly.", "detail": str(exc)},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        review = Review.objects.create(
            user=request.user,
            language=language,
            original_code=code,
            ai_response=result["ai_response"],
            refactored_code=result["refactored_code"],
            score=result["score"],
            ai_confidence=result["ai_confidence"],
            title=_auto_title(code, language),
        )

        # Update this user's favorite-language usage counter.
        fav, _ = FavoriteLanguage.objects.get_or_create(user=request.user, language=language)
        fav.usage_count += 1
        fav.save(update_fields=["usage_count", "last_used"])

        return Response(ReviewDetailSerializer(review).data, status=status.HTTP_201_CREATED)


def _auto_title(code: str, language: str) -> str:
    """Generates a short readable title for the history list, e.g. 'python snippet (42 lines)'."""
    line_count = len(code.strip().splitlines()) or 1
    return f"{language} snippet ({line_count} line{'s' if line_count != 1 else ''})"


class ReviewHistoryView(generics.ListAPIView):
    """
    GET /api/history/?search=fibonacci&language=python&ordering=-score
    Paginated (10 per page by default), searchable, filterable list of the
    logged-in user's past reviews.
    """
    serializer_class = ReviewListSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ["language"]
    search_fields = ["title", "original_code"]
    ordering_fields = ["created_at", "score"]
    ordering = ["-created_at"]

    def get_queryset(self):
        return Review.objects.filter(user=self.request.user)


class ReviewDetailView(generics.RetrieveDestroyAPIView):
    """
    GET    /api/history/<id>/  -> full details of one review
    DELETE /api/history/<id>/  -> delete a review from history
    """
    serializer_class = ReviewDetailSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        # Users can only ever see/delete THEIR OWN reviews.
        return Review.objects.filter(user=self.request.user)


class DashboardStatsView(APIView):
    """
    GET /api/dashboard/
    Returns the numbers shown on the dashboard cards: total reviews,
    average score, favorite language, and the 5 most recent reviews.
    """
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        qs = Review.objects.filter(user=request.user)
        favorite = FavoriteLanguage.objects.filter(user=request.user).order_by("-usage_count").first()

        data = {
            "total_reviews": qs.count(),
            "average_score": round(qs.aggregate(avg=Avg("score"))["avg"] or 0, 2),
            "favorite_language": favorite.language if favorite else None,
            "language_breakdown": list(
                qs.values("language").annotate(count=Count("id")).order_by("-count")
            ),
            "recent_reviews": ReviewListSerializer(qs[:5], many=True).data,
        }
        return Response(data)


# ---------------------------------------------------------------------------
# PAGE VIEWS (render HTML templates)
# ---------------------------------------------------------------------------

def dashboard_page(request):
    return render(request, "review/dashboard.html")


def review_page(request):
    return render(request, "review/review.html")


def history_page(request):
    return render(request, "review/history.html")


def history_detail_page(request, pk):
    return render(request, "review/history_detail.html", {"review_id": pk})
