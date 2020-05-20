from django.core.management.base import BaseCommand, CommandError
from elsawebsite.utils.rate import get_currency_rate


class Command(BaseCommand):
    help = 'Closes the specified poll for voting'

    def add_arguments(self, parser):
        pass

    def handle(self, *args, **options):
        # write code here
        print('Vooo')
        print('Keqyyy', get_currency_rate())
        pass
    
