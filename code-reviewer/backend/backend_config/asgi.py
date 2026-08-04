"""
ASGI entrypoint used by async servers (uvicorn, daphne) to run Django.
"""
import os
from django.core.asgi import get_asgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "backend_config.settings")
application = get_asgi_application()
