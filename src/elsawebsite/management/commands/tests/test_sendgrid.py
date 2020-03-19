from django.core.management.base import BaseCommand, CommandError
from datetime import timedelta
from django.utils import timezone

from elsawebsite.baseviews import BaseView, BasePaymentView


class Command(BaseCommand):
    help = 'Test dhl'

    def add_arguments(self, parser):
        pass

    def handle(self, *args, **options):
        BasePaymentView().send_email('Hung', 'viethungttbk@gmail.com', ['test'], 'TEST', 'VN')
