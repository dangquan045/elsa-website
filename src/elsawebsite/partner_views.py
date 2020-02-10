import datetime
import json
import logging
import gspread
import os
import requests
from oauth2client.service_account import ServiceAccountCredentials
from django.conf import settings
from django.contrib.gis.geoip2 import GeoIP2
from django.core.mail import send_mail
from django.shortcuts import (redirect, render)
from django.views.generic import TemplateView
from django.views import View
from django.http import (HttpResponse, HttpResponseRedirect, HttpResponseNotFound)
from .utils import *
from .landing_views import BaseLandingView
reader = GeoIP2(settings.GEOIP_PATH)

logger = logging.getLogger('logdna')


class SeacTH(View):
    page_template = 'promo_campaigns/seac_new_template.html'
    paypal_code = "AW8HVUM8ZBRHG"
    title = 'ELSA-SEACThailand'

    def get(self, request):
        country = get_ip(request)
        device = "!iPhone"
        try:
            user_agent = request.META.get('HTTP_USER_AGENT', '').lower()
            if "iphone" in user_agent.lower():
                device = "iPhone"
        except:
            logger.error('Failed to get user agent')

        return render(request, self.page_template, {
            'title': self.title,
            'discount_code': "",
            'paypal_code': self.paypal_code,
            'special_bogo_display': 'none !important;',
            'facebook_ids': facebook_ids(),
            'country': country,
            'device': device,
            'elsa_info': ELSA_INFO
        })


class SeacYournextu(SeacTH):
    page_template = 'promo_campaigns/seac_yournextu_new_template.html'
    paypal_code = 'SC7NU47SY597E'
    title = 'ELSA-SEACThailand-Yournextu'