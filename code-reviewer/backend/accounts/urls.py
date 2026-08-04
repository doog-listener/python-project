"""
HTML page routes for the accounts app (NOT the API routes -- those live in api/urls.py).
"""
from django.urls import path
from . import views

urlpatterns = [
    path("login/", views.login_page, name="login-page"),
    path("signup/", views.signup_page, name="signup-page"),
    path("profile/", views.profile_page, name="profile-page"),
]
