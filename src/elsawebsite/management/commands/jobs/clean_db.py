import csv
import os
from datetime import timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from zohoelsa.models import Leads, LeadsFake, LeadsGlobal
from api.models import ChatbotLead
from api.models import Gsheet, PaypalPending
from api.models import SuccessPayment
from dhl.models import Shipment
from payoo.models import PayooOrder

from discount.models import UniqueDiscountCode
import boto3
client = boto3.client('s3')
BUCKET = ''

class Clean:
    def clean_lead_table(self):
        LeadsFake.objects.filter(flag=True).delete()
        LeadsFake.objects.filter(created__lt=timezone.now() - timedelta(weeks=2)).delete()
        Leads.objects.filter(created__lt=timezone.now() - timedelta(weeks=1)).delete()
        LeadsGlobal.objects.filter(updated__lt=timezone.now() - timedelta(weeks=1)).delete()
        ChatbotLead.objects.filter(updated__lt=timezone.now() - timedelta(weeks=1)).delete()

        # Voucher.objects.filter(flag=True).delete()  # small data, can keep
        Shipment.objects.filter(last_modified__lt=timezone.now() - timedelta(weeks=8)).delete()
        PayooOrder.objects.filter(last_modified__lt=timezone.now() - timedelta(weeks=2)).delete()
        SuccessPayment.objects.filter(updated__lt=timezone.now() - timedelta(weeks=24)).delete()

    def clean_gsheet_table(self):
        Gsheet.objects.filter(flag=True).delete()

    def clean_unique_discount_code(self):
        UniqueDiscountCode.objects.filter(used=True).delete()

    def clean_paypal_pending(self):
        PaypalPending.objects.filter(updated__lt=timezone.now() - timedelta(weeks=8)).delete()


class Command(BaseCommand):
    help = 'Closes the specified poll for voting'

    def add_arguments(self, parser):
        pass

    def handle(self, *args, **options):
        # write code here
        pass
