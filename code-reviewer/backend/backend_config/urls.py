"""
Root URL router.

WHAT THIS FILE DOES:
Django checks incoming URLs against this file first. Think of it as the
"front desk" that forwards each visitor (URL) to the right department:

  /admin/          -> Django's built-in admin panel
  /api/...         -> all our REST API endpoints (defined in api/urls.py)
  /api/docs/       -> interactive Swagger API documentation
  everything else  -> the HTML pages (login, dashboard, review, history...)
"""

from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

from drf_yasg.views import get_schema_view
from drf_yasg import openapi
from rest_framework import permissions

# Swagger schema definition - powers the interactive API docs at /api/docs/
schema_view = get_schema_view(
    openapi.Info(
        title="AI Code Reviewer API",
        default_version="v1",
        description="REST API for the AI Code Reviewer application",
    ),
    public=True,
    permission_classes=[permissions.AllowAny],
)

urlpatterns = [
    path("admin/", admin.site.urls),

    # All REST API endpoints live under /api/
    path("api/", include("api.urls")),

    # Swagger / OpenAPI interactive documentation
    path("api/docs/", schema_view.with_ui("swagger", cache_timeout=0), name="swagger-docs"),

    # Server-rendered HTML pages (login, signup, dashboard, review, history, profile)
    path("", include("review.urls")),
    path("", include("accounts.urls")),
]

# Serve uploaded media files (avatars, generated PDFs) while developing.
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
