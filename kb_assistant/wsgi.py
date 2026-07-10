"""WSGI config for kb_assistant project."""
import os
from django.core.wsgi import get_wsgi_application
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'kb_assistant.settings')
application = get_wsgi_application()
