from django.core.management.base import BaseCommand, CommandError
from elsawebsite.utils import voucher_util


class Command(BaseCommand):
    help = 'Test dhl'

    def add_arguments(self, parser):
        pass

    def handle(self, *args, **options):
        print(voucher_util.get_reserved_voucher('APPEN01',
                                                'one_year_credit',
                                                35.99,
                                                1))
