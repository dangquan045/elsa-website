from django.core.management.base import BaseCommand, CommandError
from datetime import timedelta
from django.utils import timezone


class Command(BaseCommand):
    help = 'Test dhl'

    def add_arguments(self, parser):
        pass

    def handle(self, *args, **options):
        d = timezone.now() + timedelta(days=2)
        print(d.strftime('%Y%m%d'))
