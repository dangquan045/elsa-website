import json
import logging

from django.core.management.base import BaseCommand, CommandError

from discount.models import UniqueDiscountCode
from elsawebsite.baseviews import BaseView, BasePaymentView
from elsawebsite.utils import PayooTweak
import csv

class Command(BaseCommand):
    help = 'gen unique discount'

    def add_arguments(self, parser):
        pass

    def handle(self, *args, **options):
        # print(UniqueDiscountCode.batch_new(500, discount_code='HOLE6M', chunk_size=100))
        result = UniqueDiscountCode.batch_new(50000, discount_code='IFLIX', chunk_size=100)
        try:
            with open('IFLIX.csv', 'w', newline='') as csvfile:
                spamwriter = csv.writer(csvfile, delimiter=' ',
                                        quotechar='|', quoting=csv.QUOTE_MINIMAL)
                for v in result:
                    spamwriter.writerow([v])
        except Exception as e:
            print(str(e))

        try:
            with open('IFLIX.txt', 'w') as textfile:
                json.dump(result, textfile)
        except:
            print('xxx')
