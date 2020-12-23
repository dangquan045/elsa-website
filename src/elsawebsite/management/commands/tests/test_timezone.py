from django.core.management.base import BaseCommand, CommandError
from datetime import timedelta, datetime
from django.utils import timezone

class Command(BaseCommand):
    help = 'Closes the specified poll for voting'

    def add_arguments(self, parser):
        pass

    def handle(self, *args, **options):
        print((timezone.now() + timedelta(hours=7)).strftime("%Y-%m-%dT%H:%M:%S"))
