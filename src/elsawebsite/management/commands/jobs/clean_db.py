import csv
import os
from datetime import timedelta

from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from zohoelsa.models import Leads, LeadsFake, LeadsGlobal
from api.models import ChatbotLead
from api.models import Gsheet, PaypalPending, AffiliateTracking
from api.models import FreeVoucher, FreeVoucherAll, FreeVoucherPhoneLimit  # keep for check phone later?
from api.models import SuccessPayment, Voucher  # need to keep for get Referral report?
from dhl.models import Shipment
from payoo.models import PayooOrder

from discount.models import UniqueDiscountCode
import boto3
client = boto3.client('s3')
BUCKET = ''

class Clean:
    def saving_to_s3(self, table_name, rows):
        # -> csv -> upload -> delete local?
        file = ''
        writer = csv.writer(file)
        writer.writerow(keys)
        for row in rows:
            output.append([self.get_item(row, key) for key in keys])
        writer.writerows(output)

        key_path = f'{table_name}/{timezone.now().strftime("%Y%m%d")}.csv'
        client.upload_file(file, BUCKET, key_path)
        os.remove(file)
        pass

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

    def clean_affiliate_tracking(self):
        AffiliateTracking.objects.filter(flag=True).delete()


class Command(BaseCommand):
    help = 'Closes the specified poll for voting'

    def add_arguments(self, parser):
        pass

    def handle(self, *args, **options):
        # write code here
        pass
