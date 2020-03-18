from django.core.management.base import BaseCommand, CommandError

from api.models import FreeVoucher


class Command(BaseCommand):
    help = 'Test dhl'

    def add_arguments(self, parser):
        pass

    def handle(self, *args, **options):
        d = FreeVoucher.query('84988034925')
        print(d)
