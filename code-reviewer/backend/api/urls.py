"""
Central REST API router.

WHAT THIS FILE DOES:
Every URL under /api/ is defined here. This is the single source of truth
for the API surface listed in the project requirements:

  POST   /api/signup/
  POST   /api/login/
  POST   /api/login/refresh/
  POST   /api/logout/
  POST   /api/review/
  GET    /api/history/
  GET    /api/history/<id>/
  DELETE /api/history/<id>/
  GET    /api/history/<id>/download/pdf/
  GET    /api/history/<id>/download/markdown/
  GET    /api/profile/
  PUT    /api/profile/
  GET    /api/dashboard/
"""

from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView

from accounts.views import SignupView, LoginView, LogoutView, ProfileView
from review.views import (
    ReviewCreateView, ReviewHistoryView, ReviewDetailView, DashboardStatsView,
)
from .downloads import download_pdf, download_markdown

urlpatterns = [
    # --- Authentication ---
    path("signup/", SignupView.as_view(), name="api-signup"),
    path("login/", LoginView.as_view(), name="api-login"),
    path("login/refresh/", TokenRefreshView.as_view(), name="api-login-refresh"),
    path("logout/", LogoutView.as_view(), name="api-logout"),

    # --- Profile ---
    path("profile/", ProfileView.as_view(), name="api-profile"),

    # --- Code review ---
    path("review/", ReviewCreateView.as_view(), name="api-review-create"),

    # --- History ---
    path("history/", ReviewHistoryView.as_view(), name="api-history"),
    path("history/<int:pk>/", ReviewDetailView.as_view(), name="api-history-detail"),
    path("history/<int:pk>/download/pdf/", download_pdf, name="api-history-download-pdf"),
    path("history/<int:pk>/download/markdown/", download_markdown, name="api-history-download-md"),

    # --- Dashboard ---
    path("dashboard/", DashboardStatsView.as_view(), name="api-dashboard"),
]
