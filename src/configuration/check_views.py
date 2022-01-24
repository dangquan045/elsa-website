import json

from django.conf import settings
from django.shortcuts import render
from django.views import View
from django.http import HttpResponseNotFound

from elsawebsite.utils import gsheet, s3
from .data import configuration
import logging
from django.utils import timezone
logger = logging.getLogger(__name__)


def to_date(s):
    x = timezone.datetime.fromisoformat(s)
    if settings.USE_TZ:
        return x.astimezone(timezone.utc)
    else:
        return x


class CurrencyRateView(View):
    _template = 'vn/check_variables.html'

    def get(self, request):
        context = {}
        try:
            # add variable you want to check here
            context['data'] = s3.currency_ratio()['quotes']
        except Exception as e:
            return HttpResponseNotFound(f'<h1>Error: {e}</h1>')

        return render(request, self._template, context)


class Check(View):
    _template = 'vn/check_variables.html'

    def get(self, request):
        context = {}
        try:
            # add variable you want to check here
            context['data'] = {
                'CURRENT_YEAR': gsheet.get_current_year(),
                'REV_TRACKING_IDs': gsheet.REV_TRACKING_IDs,
                'REV_TRACKING_ID': gsheet.get_rev_tracking_id(),
                'AUTOMATED_PAYPAL_TRACKING_SHEET_ORDER': gsheet.get_automated_voucher_record_paypal_year_sheet(),
                'AUTOMATED_PAYOO_TRACKING_SHEET_ORDER': gsheet.get_automated_voucher_record_payoo_year_sheet(),
                'SHOPEE': {
                    'SHOPEE_PAYMENT_URL': settings.SHOPEE_PAYMENT_URL,
                    'SHOPEE_CLIENT_ID_WEB': settings.SHOPEE_CLIENT_ID_WEB,
                    'SHOPEE_CLIENT_ID_APP': settings.SHOPEE_CLIENT_ID_APP,
                    'SHOPEE_MERCHANT_EXT_ID': settings.SHOPEE_MERCHANT_EXT_ID,
                    'SHOPEE_STORE_EXT_ID': settings.SHOPEE_STORE_EXT_ID,
                },
                'configuration_global': configuration(),
            }
        except Exception as e:
            return HttpResponseNotFound(f'<h1>Error: {e}</h1>')

        return render(request, self._template, context)