import logging

from django.core.management.base import BaseCommand, CommandError

from elsawebsite.baseviews import BaseView, BasePaymentView
from elsawebsite.utils import PayooTweak


class Command(BaseCommand):
    help = 'Test dhl'

    def add_arguments(self, parser):
        pass

    def handle(self, *args, **options):
        for i in range(1):
            print(BasePaymentView.free_voucher(is_new=True))
