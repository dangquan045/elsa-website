from elsawebsite.discount_plan import DiscountFirst
from django.core.management.base import BaseCommand, CommandError
import uuid
import time
from helper import profile as pf


class Command(BaseCommand):
    help = 'Test dhl'

    def add_arguments(self, parser):
        pass

    def handle(self, *args, **options):
        print(DiscountFirst('TELVIPA', 'vnd').re_calulate_discount(float(895000), 'one_year_credit'))
