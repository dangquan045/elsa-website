import logging

from django.core.management.base import BaseCommand, CommandError

from elsawebsite.utils import PayooTweak


class Command(BaseCommand):
    help = 'Test dhl'

    def add_arguments(self, parser):
        pass

    def handle(self, *args, **options):
        crm_id, session = PayooTweak.get_user_info('3360854000062552253')
        print(crm_id, session)
        membership, phone, customer_email, discount_code, price_reducing_code, data_type, name = PayooTweak.break_info(
            session)
        print(membership, phone, customer_email, discount_code, price_reducing_code, data_type, name)
