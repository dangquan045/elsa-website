#!/usr/bin/env python3.5
import os
import sys

if __name__ == "__main__":
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "elsawebsite.settings")

    from observability.otel import setup_otel
    setup_otel()

    from django.core.management import execute_from_command_line

    execute_from_command_line(sys.argv)
