import json

from django.conf import settings
from django.shortcuts import render
from django.views import View
from django.http import HttpResponseNotFound, HttpResponse

from elsawebsite.utils import gsheet
from .data import CONFIGURATION_GLOBAL_KEY, update_configuration
from .models import Configuration
import logging
from django.utils import timezone
logger = logging.getLogger(__name__)


def to_date(s):
    x = timezone.datetime.fromisoformat(s)
    if settings.USE_TZ:
        return x.astimezone(timezone.utc)
    else:
        return x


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
            }
        except Exception as e:
            return HttpResponseNotFound(f'<h1>Error: {e}</h1>')

        return render(request, self._template, context)