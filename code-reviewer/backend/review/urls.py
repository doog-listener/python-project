"""
HTML page routes for the review app.
"""
from django.urls import path
from . import views

urlpatterns = [
    path("", views.dashboard_page, name="home"),
    path("dashboard/", views.dashboard_page, name="dashboard-page"),
    path("review/", views.review_page, name="review-page"),
    path("history/", views.history_page, name="history-page"),
    path("history/<int:pk>/", views.history_detail_page, name="history-detail-page"),
]
