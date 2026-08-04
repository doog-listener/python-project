from django.contrib import admin
from .models import Review, FavoriteLanguage


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "language", "score", "ai_confidence", "created_at")
    list_filter = ("language", "created_at")
    search_fields = ("user__username", "title")
    readonly_fields = ("created_at",)


@admin.register(FavoriteLanguage)
class FavoriteLanguageAdmin(admin.ModelAdmin):
    list_display = ("user", "language", "usage_count", "last_used")
    list_filter = ("language",)
