import logging

from django.core.management.base import BaseCommand, CommandError

from discount.models import UniqueDiscountCode
from elsawebsite.baseviews import BaseView, BasePaymentView
from elsawebsite.utils import PayooTweak


class Command(BaseCommand):
    help = 'gen unique discount'

    def add_arguments(self, parser):
        pass

    def handle(self, *args, **options):
        print(UniqueDiscountCode.batch_new(500, discount_code='HOLE1Y', chunk_size=100))
