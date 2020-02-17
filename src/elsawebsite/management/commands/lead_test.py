from django.core.management.base import BaseCommand, CommandError
from elsawebsite.utils.zoho import *
from helper import profile as pf
from django.conf import settings
from django.core.mail import EmailMultiAlternatives

class Command(BaseCommand):
    help = 'Closes the specified poll for voting'

    def add_arguments(self, parser):
        pass

    def handle(self, *args, **options):
        crm_id = "NONZOHO-999a26fc-5a78-44f7-ad81-e2295e10c417"
        subject_email = f'CRM ID {crm_id} nonzoho'
        content_email = 'TEST content'
        to_email = ['pham.minh@elsanow.io', 'minhpn@tinhvan.com']
        try:
            msg = EmailMultiAlternatives(subject_email, content_email, settings.EMAIL_HOST_USER, to_email)
            msg.send()
        except Exception as e:
            print('--e', str(e))
        # try:
        #     convert_lead_to_deal('NONZOHO-a7dc70d6-19ac-4e61-9767-e58332b9a636', 'MOMO', '7689', 'deal_name_456', ['code1234'])
        # except Exception as e:
        #     print('excp', str(e))