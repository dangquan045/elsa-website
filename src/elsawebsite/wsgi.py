"""
WSGI config for elsawebsite project.

It exposes the WSGI callable as a module-level variable named ``application``.

For more information on this file, see
https://docs.djangoproject.com/en/1.9/howto/deployment/wsgi/
"""

import os

from django.core.wsgi import get_wsgi_application
from observability.otel import setup_otel

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "elsawebsite.settings")

setup_otel()
application = get_wsgi_application()
