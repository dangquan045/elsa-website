from django.core.management.base import BaseCommand, CommandError

from api.models import FreeVoucher


class Command(BaseCommand):
    help = 'Test dhl'

    def add_arguments(self, parser):
        pass

    def handle(self, *args, **options):
        # d = FreeVoucher.query('0814538798')
        # print(d)

        x = FreeVoucher.get('covid8c7a921a')
        print(x.still_effective())
