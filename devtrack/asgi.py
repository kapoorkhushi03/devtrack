"""ASGI entry point for the DevTrack project."""
import os

from django.core.asgi import get_asgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "devtrack.settings")

application = get_asgi_application()
