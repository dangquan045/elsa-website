import logging

from django.core.management.base import BaseCommand, CommandError
from datetime import timedelta
from django.utils import timezone
from api.models import FreeVoucher
from elsawebsite import utils

logger = logging.getLogger('logdna')
class Command(BaseCommand):
    help = 'Test dhl'

    def add_arguments(self, parser):
        pass

    def handle(self, *args, **options):
        sms_number = 71750
        print(utils.SMS.send_sms('+84814538798', f"ELSA verification number {sms_number}"))
        # print(utils.FPT.send_sms('+91 9871456023', 'ELSA verification code 123456'))
        # users = FreeVoucher.objects.filter(voucher__isnull=True, sms_number__isnull=False, phone__startswith='+66').values('phone', 'sms_number').order_by('created')
        # for user in set(users):
        #     print(user['phone'], user['sms_number'])
        #     try:
        #         print(utils.SMS.send_sms(user['phone'], f"ELSA verification number {user['sms_number']}"))
        #     except Exception as e:
        #         logger.warning(str(e))
        #     print('--------------------------------------------------------------------')
        # xs = [{'To': '+66922845587', 'From': '+19099134771', 'Body': 'ELSA verification number 73793'},
        #      {'To': '+66922845587', 'From': '+19099134771', 'Body': 'ELSA verification number 33369'},
        #      {'To': '+66814392588', 'From': '+19099134771', 'Body': 'ELSA verification number 71644'},
        #      {'To': '+66922845587', 'From': '+19099134771', 'Body': 'ELSA verification number 66229'},
        #      {'To': '+66922845587', 'From': '+19099134771', 'Body': 'ELSA verification number 48507'}
        #      ]
        # for x in xs:
        #     print(utils.SMS.send_sms(x['To'], x['Body']))
