from elsawebsite.utils.redis import EXCHANGE_CRM_MEM
from django.core.management.base import BaseCommand, CommandError
import uuid


class Command(BaseCommand):
    help = 'Test dhl'

    def add_arguments(self, parser):
        pass

    def handle(self, *args, **options):
        EXCHANGE_CRM_MEM.set('xxx', 'yyy')
        print(EXCHANGE_CRM_MEM.get('xxx') == 'yyy')
        x = EXCHANGE_CRM_MEM.get('NONZOHO-089b459f-8ea9-4396-b4ed-ffb8e343707c_1')
        print(str(x))
        print(str(x) == 'working')
        key = str(uuid.uuid4())[:8]
        EXCHANGE_CRM_MEM[key] = 1
        print(EXCHANGE_CRM_MEM.keys())
