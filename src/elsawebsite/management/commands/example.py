from django.core.management.base import BaseCommand, CommandError
from elsawebsite.utils.rate import get_currency_rate
from elsawebsite.utils import s3


class Command(BaseCommand):
    help = 'Closes the specified poll for voting'

    def add_arguments(self, parser):
        pass
    
    def get_usd_ratio(self, currency='usd'):
        currency = currency.upper()
        currency_ratio = s3.currency_ratio
        if not currency_ratio['success']:
            raise ValueError('Currency rate is not exist')

        ratio = currency_ratio['quotes']

        return float(ratio[f"USD{currency}"])



    def handle(self, *args, **options):
        print('==DONE',self.get_usd_ratio('VND'))

        pass
    
