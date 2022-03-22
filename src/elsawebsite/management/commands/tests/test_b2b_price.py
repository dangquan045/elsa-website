from django.core.management.base import BaseCommand, CommandError

from api.views_b2b_payment import CheckPaypal


class Command(BaseCommand):
    help = 'Closes the specified poll for voting'

    def add_arguments(self, parser):
        pass

    def handle(self, *args, **options):
        print(CheckPaypal().check_price('xxx', 'usd', 100, {'one_year_credit': 3, 'six_months_credit': 6}))
        print(CheckPaypal().check_price('B2BSMALL', 'usd', 100, {'one_year_credit': 3, 'six_months_credit': 6}))
        print(CheckPaypal().check_price('B2BSMALL', 'usd', 100, {'one_year_credit': 30, 'six_months_credit': 21}))
        print(CheckPaypal().check_price('B2BMEDIUM', 'usd', 1650.69, {'one_year_credit': 30, 'six_months_credit': 21}))
        pass
