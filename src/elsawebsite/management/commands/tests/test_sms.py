from django.core.management.base import BaseCommand, CommandError
from datetime import timedelta
from django.utils import timezone

from elsawebsite import utils


class Command(BaseCommand):
    help = 'Test dhl'

    def add_arguments(self, parser):
        pass

    def handle(self, *args, **options):
        print(utils.SMS.send_sms('+62811910808', 'ELSA verification code 123456'))
        # print(utils.FPT.send_sms('+91 9871456023', 'ELSA verification code 123456'))
