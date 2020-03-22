import json

from django.core.management.base import BaseCommand, CommandError
from django.http import HttpRequest

from api.models import FreeVouchers
from api.views import SMSFreeCode


class Command(BaseCommand):
    help = 'Test dhl'

    def add_arguments(self, parser):
        pass

    def handle(self, *args, **options):
        data = {
            'phone': '84814538799',
            'content_sms': 'covidf715ffa7',
            'hash': 'Hung'
        }
        request = HttpRequest()
        request._body = json.dumps(data)
        print(SMSFreeCode().post(request).serialize())

