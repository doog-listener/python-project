"""
Serializers for the accounts app.

WHAT SERIALIZERS DO (in plain English):
A serializer is a translator between Python objects (Django model instances)
and JSON (what the frontend/JavaScript understands). It also VALIDATES
incoming data before it touches the database -- e.g. making sure passwords
match, emails are unique, etc.
"""

from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers

User = get_user_model()


class SignupSerializer(serializers.ModelSerializer):
    """Handles new user registration + validates password strength/match."""

    password = serializers.CharField(write_only=True, required=True, validators=[validate_password])
    password2 = serializers.CharField(write_only=True, required=True, label="Confirm password")

    class Meta:
        model = User
        fields = ("id", "username", "email", "password", "password2")

    def validate_email(self, value):
        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError("A user with this email already exists.")
        return value

    def validate(self, attrs):
        if attrs["password"] != attrs["password2"]:
            raise serializers.ValidationError({"password2": "Passwords do not match."})
        return attrs

    def create(self, validated_data):
        validated_data.pop("password2")
        # create_user() takes care of properly HASHING the password -- we
        # never store plain-text passwords in the database.
        user = User.objects.create_user(
            username=validated_data["username"],
            email=validated_data["email"],
            password=validated_data["password"],
        )
        return user


class LoginSerializer(serializers.Serializer):
    """Simple input validation for the login endpoint."""
    username = serializers.CharField()
    password = serializers.CharField(write_only=True)


class UserProfileSerializer(serializers.ModelSerializer):
    """Used for GET /api/profile/ and PUT /api/profile/."""

    total_reviews = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = (
            "id", "username", "email", "bio", "avatar",
            "favorite_language", "dark_mode", "date_joined", "total_reviews",
        )
        read_only_fields = ("id", "username", "date_joined", "total_reviews")

    def get_total_reviews(self, obj):
        return obj.reviews.count()
