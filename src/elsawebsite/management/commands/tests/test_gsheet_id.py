from django.core.management.base import BaseCommand, CommandError

from configuration.models import RevenueTrackingSheet
from elsawebsite.baseviews import MultiMembership
from elsawebsite.utils.gsheet import get_rev_tracking_id, get_automated_voucher_record_paypal_year_sheet, \
    get_automated_voucher_record_payoo_year_sheet


class Command(BaseCommand):
    help = 'Description: this is dummy job'

    def add_arguments(self, parser):
        pass

    def handle(self, *args, **options):
        # write code here to do job, print, debug
        REV_TRACKING_IDs = RevenueTrackingSheet.get_all()
        print(REV_TRACKING_IDs, get_rev_tracking_id(), get_automated_voucher_record_paypal_year_sheet(), get_automated_voucher_record_payoo_year_sheet())
