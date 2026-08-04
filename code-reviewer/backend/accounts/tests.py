"""
Unit tests for authentication endpoints.
Run with: python manage.py test accounts
"""
from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

User = get_user_model()


class SignupTests(APITestCase):
    def test_signup_creates_user_and_returns_tokens(self):
        url = reverse("api-signup")
        data = {
            "username": "testuser",
            "email": "test@example.com",
            "password": "StrongPass123!",
            "password2": "StrongPass123!",
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIn("tokens", response.data)
        self.assertTrue(User.objects.filter(username="testuser").exists())

    def test_signup_fails_on_password_mismatch(self):
        url = reverse("api-signup")
        data = {
            "username": "testuser2",
            "email": "test2@example.com",
            "password": "StrongPass123!",
            "password2": "DifferentPass123!",
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)


class LoginTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="loginuser", password="StrongPass123!")

    def test_login_success(self):
        url = reverse("api-login")
        response = self.client.post(url, {"username": "loginuser", "password": "StrongPass123!"})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("access", response.data)
        self.assertIn("refresh", response.data)

    def test_login_wrong_password(self):
        url = reverse("api-login")
        response = self.client.post(url, {"username": "loginuser", "password": "wrong"})
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)


class ProfileTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="profileuser", password="StrongPass123!")
        self.client.force_authenticate(user=self.user)

    def test_get_profile_requires_auth(self):
        self.client.force_authenticate(user=None)
        response = self.client.get(reverse("api-profile"))
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_get_profile_authenticated(self):
        response = self.client.get(reverse("api-profile"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["username"], "profileuser")
