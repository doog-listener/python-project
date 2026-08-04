"""
Views for the accounts app.

WHAT THIS FILE DOES:
Contains two kinds of views:

1. API VIEWS (used by JavaScript via fetch()) - these return JSON:
   - SignupView       -> POST /api/signup/
   - LoginView        -> POST /api/login/   (returns JWT access+refresh tokens)
   - LogoutView       -> POST /api/logout/  (blacklists the refresh token)
   - ProfileView       -> GET/PUT /api/profile/

2. PAGE VIEWS (return HTML) - these just render templates. All the real
   work happens client-side via JavaScript calling the API views above.
"""

import logging

from django.contrib.auth import get_user_model
from django.shortcuts import render
from rest_framework import generics, status, permissions
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken, TokenError
from rest_framework_simplejwt.views import TokenObtainPairView

from .serializers import SignupSerializer, LoginSerializer, UserProfileSerializer

logger = logging.getLogger(__name__)
User = get_user_model()


# ---------------------------------------------------------------------------
# API VIEWS
# ---------------------------------------------------------------------------

class SignupView(generics.CreateAPIView):
    """
    POST /api/signup/
    Body: { "username": "...", "email": "...", "password": "...", "password2": "..." }
    Creates a new user account. Open to anyone (AllowAny).
    """
    queryset = User.objects.all()
    serializer_class = SignupSerializer
    permission_classes = [permissions.AllowAny]
    throttle_scope = "auth"

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        logger.info("New user registered: %s", user.username)

        # Auto-login the user right after signup by issuing JWT tokens,
        # so they don't have to log in again manually.
        refresh = RefreshToken.for_user(user)
        return Response(
            {
                "message": "Account created successfully.",
                "user": {"id": user.id, "username": user.username, "email": user.email},
                "tokens": {"access": str(refresh.access_token), "refresh": str(refresh)},
            },
            status=status.HTTP_201_CREATED,
        )


class LoginView(TokenObtainPairView):
    """
    POST /api/login/
    Body: { "username": "...", "password": "..." }
    Returns a JWT access token (short-lived) and refresh token (long-lived).
    We reuse SimpleJWT's built-in TokenObtainPairView which already checks
    the username/password against the hashed password in the database.
    """
    throttle_scope = "auth"


class LogoutView(APIView):
    """
    POST /api/logout/
    Body: { "refresh": "<refresh_token>" }
    "Logging out" with JWT means blacklisting the refresh token so it can
    never be used again to generate new access tokens.
    """
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        try:
            refresh_token = request.data["refresh"]
            token = RefreshToken(refresh_token)
            token.blacklist()
            logger.info("User logged out: %s", request.user.username)
            return Response({"message": "Logged out successfully."}, status=status.HTTP_205_RESET_CONTENT)
        except (KeyError, TokenError):
            return Response({"error": "Invalid or missing refresh token."}, status=status.HTTP_400_BAD_REQUEST)


class ProfileView(generics.RetrieveUpdateAPIView):
    """
    GET /api/profile/  -> returns the logged-in user's profile
    PUT /api/profile/  -> updates bio, avatar, favorite_language, dark_mode
    """
    serializer_class = UserProfileSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_object(self):
        return self.request.user


# ---------------------------------------------------------------------------
# PAGE VIEWS (render HTML templates)
# ---------------------------------------------------------------------------

def login_page(request):
    return render(request, "accounts/login.html")


def signup_page(request):
    return render(request, "accounts/signup.html")


def profile_page(request):
    return render(request, "accounts/profile.html")
