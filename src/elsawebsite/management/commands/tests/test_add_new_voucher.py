from django.core.management.base import BaseCommand, CommandError
from django.conf import settings

from elsawebsite.baseviews import BasePaymentView


class Command(BaseCommand):
    help = 'Test'

    def add_arguments(self, parser):
        pass

    def handle(self, *args, **options):
        print(BasePaymentView.gen_voucher_list('two_year_credit', 1, 80, 'INFKINYJA', 80, method='paypal'))
