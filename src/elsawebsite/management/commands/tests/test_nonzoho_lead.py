from django.core.management.base import BaseCommand, CommandError
from elsawebsite.utils.zoho import *
import logging
logger = logging.getLogger('logdna')


class Command(BaseCommand):
    help = 'Closes the specified poll for voting'

    def add_arguments(self, parser):
        pass

    def handle(self, *args, **options):
        try:
            convert_lead_to_deal('NONZOHO-a7dc70d6-19ac-4e61-9767-e58332b9a636', 'MOMO', '7689', 'deal_name_456', ['code1234'])
        except Exception as e:
            print('excp', str(e))
