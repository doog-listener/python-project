from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import User


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    """Shows our custom fields (favorite_language, dark_mode) in /admin/."""
    fieldsets = BaseUserAdmin.fieldsets + (
        ("Extra profile info", {"fields": ("bio", "avatar", "favorite_language", "dark_mode")}),
    )
    list_display = ("username", "email", "favorite_language", "is_staff", "date_joined")
