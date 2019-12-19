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
reader = GeoIP2(settings.GEOIP_PATH)

logger = logging.getLogger('logdna')


###################### DISCOUNT CAMPAIGNS ######################################

class AppSpecialnpl(View):
    def get(self, request):
        # country = get_ip(request)
        # device = ""
        # try:
        # 	user_agent = request.META.get('HTTP_USER_AGENT', '').lower()
        # 	logger.debug("user_agent: ", user_agent.lower())
        # except:
        # 	logger.debug("error geting user agent")
        page_template = 'promo_campaigns/special_jp_template.html'
        paypal_code = "JF4J2KWALZE8C"  # 9980 Yen
        return render(request, page_template, {
            'deal_name': "App Special",
            'discount_code': "APPJAPL",
            'paypal_code': paypal_code,
            'special_bogo_display': 'none !important;',
            'facebook_ids': facebook_ids(),
            'device': 'iPhone'
        })


class AppSpecialnph(View):
    def get(self, request):
        country = get_ip(request)
        device = ""
        try:
            user_agent = request.META.get('HTTP_USER_AGENT', '').lower()
        except:
            logger.debug("error geting user agent")
        page_template = 'promo_campaigns/special_jp_template.html'
        paypal_code = "P7WQFG97GM7L4"  # 13480 Yen

        return render(request, page_template, {
            'deal_name': "App Special",
            'discount_code': "APPJAPH",
            'paypal_code': paypal_code,
            'special_bogo_display': 'none !important;',
            'facebook_ids': facebook_ids(),
            'device': 'iPhone'
        })


class AppSpecialEN(View):
    def get(self, request):
        country = get_ip(request)
        device = ""
        online_code = ""
        discount_code = "APPSPECIAL"
        try:
            user_agent = request.META.get('HTTP_USER_AGENT', '').lower()
            if "iphone" in user_agent.lower():
                device = "iPhone"
            else:
                device = "!iPhone"
        except:
            logger.debug("error geting user agent")
        if (country == 'VN') or request.LANGUAGE_CODE == 'vi':
            page_template = 'promo_campaigns/new_holiday_vn_template.html'
            paypal_code = "VF6DFYDBH2M8Q"
            discount_code = "APPSPECIAL"
            online_code = "APPVI"
        elif(country == 'JP') or request.LANGUAGE_CODE == 'ja':
            page_template = 'promo_campaigns/special_jp_template.html'
            if device == "iPhone":
                paypal_code = "GHCUA848T8P6W"
            else:
                paypal_code = "VSM8WTHTL2UV2"
        elif(country == 'IN'):
            page_template = 'promo_campaigns/new_holiday_template.html'
            paypal_code = "MSHWPYTWTD57C"
        elif(country == "TH"):
            page_template = 'promo_campaigns/new_holiday_template.html'
            paypal_code = "Z65DUWK3TE4JC"
        else:
            if(country == 'US'):
                if device == "iPhone":
                    paypal_code = "THVGEBS48992E"
                else:
                    paypal_code = "XAEXLDNRL5XEC"
            else:
                paypal_code = "PUCPFPHZ3PNSN"
            page_template = 'promo_campaigns/new_holiday_template.html'
        logger.info("User visit landing page appspecial from country %s, Paypal code: %s" %
                    (country, paypal_code))
        print("landing_page: %s" % page_template)
        return render(request, page_template, {
            'deal_name': "App Special",
            'pixel_id': "1932551870109661",
            'online_code': online_code,
            'discount_code': discount_code,
            'paypal_code': paypal_code,
            'special_bogo_display': 'none !important;',
            'facebook_ids': facebook_ids(),
            'country': country,
            'device': device
        })


class SeacTH(View):
    page_template = 'promo_campaigns/seac_tl_template.html'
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
            'device': device
        })


class SeacYournextu(SeacTH):
    page_template = 'promo_campaigns/seac_yournextu_template.html'
    paypal_code = 'SC7NU47SY597E'
    title = 'ELSA-SEACThailand-Yournextu'


class LearningEnglish(View):
    def get(self, request):
        page_template = 'vn/lp12_chuantienganh.html'
        return render(request, page_template, {
            'lead_source': 'LP12',
            'deal_name': '',
            'discount_code': '',
            'online_code': '',
            'paypal_code': '',
            'facebook_ids': facebook_ids()
        })


class AppSpecialVN(View):
    def get(self, request):
        page_template = 'promo_campaigns/new_holiday_vn_template.html'
        return render(request, page_template, {
            'pixel_id': "1932551870109661",
            'deal_name': "App Special",
            'discount_code': "APPVI",
            'online_code': "APPVI",
            'paypal_code': "VF6DFYDBH2M8Q",
            'special_bogo_display': 'none !important;',
            'facebook_ids': facebook_ids()
        })


class AppSpecialCd3(View):
    def get(self, request):
        page_template = 'promo_campaigns/appspecial-cd3.html'
        return render(request, page_template, {
            'pixel_id': "1932551870109661",
            'deal_name': "App Special",
            'discount_code': "APPVI02",
            'online_code': "APPVI",
            'paypal_code': "VF6DFYDBH2M8Q",
            'special_bogo_display': 'none !important;',
            'facebook_ids': facebook_ids()
        })


class AppSpecialCd4(View):
    def get(self, request):
        page_template = 'promo_campaigns/appspecial-cd4.html'
        return render(request, page_template, {
            'pixel_id': "1932551870109661",
            'deal_name': "App Special",
            'discount_code': "APPVI03",
            'online_code': "APPVI",
            'paypal_code': "YN6AHRJX9PJE4",
            'special_bogo_display': 'none !important;',
            'facebook_ids': facebook_ids()
        })


class Promembership(View):
    def get(self, request):
        country = get_ip(request)
        if(country == 'VN'):
            page_template = 'promo_campaigns/promembership_vn_template.html'
            paypal_code = "VF6DFYDBH2M8Q"
        elif(request.LANGUAGE_CODE == 'ja'):
            page_template = 'promo_campaigns/special_jp_template.html'
            paypal_code = "8RMNU457L6Q8G"
        elif(country == 'IN'):
            page_template = 'promo_campaigns/new_holiday_template.html'
            paypal_code = "285VUTEEEC7HY"
        elif(country == "TH"):
            page_template = 'promo_campaigns/new_holiday_template.html'
            paypal_code = "TPE9YY5TLN9WA"
        else:
            if(country == 'US'):
                paypal_code = "THVGEBS48992E"
            else:
                paypal_code = "PUCPFPHZ3PNSN"
            page_template = 'promo_campaigns/new_holiday_template.html'

        return render(request, page_template, {
            'deal_name': "App Special",
            'discount_code': "APPSPECIALVN",
            'paypal_code': paypal_code,
            'special_bogo_display': 'none !important;',
            'facebook_ids': facebook_ids(),
            'country': country,
            'device': 'iPhone'
        })


class XmasSpecial(View):
    def get(self, request):
        country = get_ip(request)
        if (country == 'VN'):
            page_template = 'promo_campaigns/xmas_template_appspecial.html'
            paypal_code = "VF6DFYDBH2M8Q"
            discount_code = "EMAVIXM"
        elif (country == 'JP'):
            page_template = 'promo_campaigns/xmas_template_jp_appspecial.html'
            paypal_code = "8RMNU457L6Q8G"
            discount_code = "EMAJPXM"
        else:
            page_template = 'promo_campaigns/xmas_template_en_appspecial.html'
            paypal_code = "PUCPFPHZ3PNSN"
            discount_code = "EMAENXM"
        return render(request, page_template, {
            'deal_name': "Xmas Special",
            'discount_code': discount_code,
            'paypal_code': paypal_code,
            'special_bogo_display': 'none !important;',
        })


class CEOSpecialEN(View):
    def get(self, request):
        country = get_ip(request)
        online_code = ""
        if(country == 'VN'):
            page_template = 'promo_campaigns/new_holiday_vn_template.html'
            paypal_code = "LEQW3MNX89J2U"
            online_code = "EMAVICE"
        elif(country == 'JP'):
            page_template = 'promo_campaigns/special_jp_template.html'
            paypal_code = "U3HPCSTJGDDPS"
        else:
            if(country == 'US'):
                paypal_code = "4E5486RLH4Y9U"
            else:
                paypal_code = "2W5EKE7QHVTJC"
            page_template = 'promo_campaigns/new_holiday_template.html'
        logger.info("User visit landing page CEO special from country %s, Paypal code: %s" %
                    (country, paypal_code))
        return render(request, page_template, {
            'deal_name': "VIP",
            'pixel_id': "1932551870109661",
            'discount_code': "CEO_GIFT",
            'paypal_code': paypal_code,
            'online_code': online_code,
            'facebook_ids': facebook_ids(),
            'country': country
        })


class CEOSpecialVN(View):
    def get(self, request):
        page_template = 'promo_campaigns/new_holiday_vn_template.html'
        return render(request, page_template, {
            'pixel_id': "1932551870109661",
            'deal_name': "VIP",
            'discount_code': "CEO_GIFTVN",
            'online_code': "EMAVICE",
            'paypal_code': "LEQW3MNX89J2U",
            'facebook_ids': facebook_ids()
        })


class Day7SpecialEN(View):
    def get(self, request):
        country = get_ip(request)
        online_code = ""
        if(country == 'VN') or request.LANGUAGE_CODE == 'vi':
            page_template = 'promo_campaigns/new_holiday_vn_template.html'
            paypal_code = "TB9CU9JZNR3PN"
            online_code = "EMAVID7"
        elif(country == 'JP') or request.LANGUAGE_CODE == 'ja':
            page_template = 'promo_campaigns/special_jp_template.html'
            paypal_code = "V69SW9JZ92ZBC"
        elif(country == 'IN'):
            page_template = 'promo_campaigns/new_holiday_template.html'
            paypal_code = "2NW9RUD95XQVC"
        else:
            if(country == 'US'):
                paypal_code = "TXGEVJJ66WJVQ"
            else:
                paypal_code = "D45K8Z8WEAZ3W"
            page_template = 'promo_campaigns/new_holiday_template.html'
        logger.info("User visit landing page Day 7 special from country %s, Paypal code: %s" %
                    (country, paypal_code))
        return render(request, page_template, {
            'pixel_id': "1932551870109661",
            'deal_name': "Day 7",
            'discount_code': "DAY7",
            'paypal_code': paypal_code,
            'online_code': online_code,
            'facebook_ids': facebook_ids(),
            'country': country
        })


class Day7SpecialVN(View):
    def get(self, request):
        page_template = 'promo_campaigns/new_holiday_vn_template.html'
        return render(request, page_template, {
            'pixel_id': "1932551870109661",
            'deal_name': "Day 7",
            'discount_code': "DAY7VN",
            'paypal_code': "V47VX83XVKDWN",
            'facebook_ids': facebook_ids()
        })


class ERG(View):
    def get(self, request):

        paypal_code = "5CX42RTF7MW34"
        discount_code = "ERGUS01"
        page_template = 'promo_campaigns/custom_discount_template.html'
        return render(request, page_template, {
            'pixel_id': "1932551870109661",
            'deal_name': "ERG",
            'discount_code': discount_code,
            'online_code': "ERG",
            'paypal_code': paypal_code,
            'facebook_ids': facebook_ids(),
            'country': "US"
        })


class EmailSpecialEN(View):
    def get(self, request):
        country = get_ip(request)
        online_code = ""
        if(country == 'VN') or request.LANGUAGE_CODE == 'vi':
            page_template = 'promo_campaigns/new_holiday_vn_template.html'
            paypal_code = "V47VX83XVKDWN"
            discount_code = "EMAILSPECIALVN"
            online_code = "EMAVIEM"
        elif(country == 'JP') or request.LANGUAGE_CODE == 'ja':
            page_template = 'promo_campaigns/special_jp_template.html'
            paypal_code = "U3HPCSTJGDDPS"
            discount_code = "EMAILSPECIALJP"
        elif(country == 'IN'):
            page_template = 'promo_campaigns/new_holiday_template.html'
            paypal_code = "RL83BSD4VJQZU"
            discount_code = "EMAILSPECIALIN"
        else:
            if(country == 'US'):
                paypal_code = '4E5486RLH4Y9U'
                discount_code = "EMAILSPECIALUS"
            else:
                paypal_code = "2W5EKE7QHVTJC"
                discount_code = "EMAILSPECIALEN"
            page_template = 'promo_campaigns/new_holiday_template.html'
        logger.info("User visit landing page Email special from country %s, Paypal code: %s" %
                    (country, paypal_code))
        return render(request, page_template, {
            'pixel_id': "1932551870109661",
            'deal_name': "Email Special",
            'discount_code': discount_code,
            'online_code': online_code,
            'paypal_code': paypal_code,
            'facebook_ids': facebook_ids(),
            'country': country
        })


class EmailSpecialVN(View):
    def get(self, request):
        page_template = 'promo_campaigns/new_holiday_vn_template.html'
        return render(request, page_template, {
            'pixel_id': "1932551870109661",
            'deal_name': "Email Special",
            'discount_code': "EMAILSPECIALVN",
            'online_code': "EMAVIEM",
            'paypal_code': "V47VX83XVKDWN",
            'facebook_ids': facebook_ids()
        })


class PressVN(View):
    def get(self, request):
        page_template = 'promo_campaigns/new_holiday_vn_template.html'
        return render(request, page_template, {
            'pixel_id': "1932551870109661",
            'deal_name': "Press",
            'discount_code': "PRESS",
            'paypal_code': "CL85RC8K2Y8X2",
            'show_teacher': True,
            'facebook_ids': facebook_ids()
        })


class FBInboxEN(View):
    def get(self, request):
        country = get_ip(request)
        if(country == 'VN'):
            page_template = 'promo_campaigns/new_holiday_vn_template.html'
        else:
            page_template = 'promo_campaigns/new_holiday_template.html'
        # logger.info("User visit landing page FB Inbox from country {}, Paypal code: {}".format(
        # 	country, paypal_code))
        return render(request, page_template, {
            'pixel_id': "1932551870109661",
            'deal_name': "FB Inbox",
            'discount_code': "FBINBOXEN",
            'paypal_code': "2W5EKE7QHVTJC",
            'facebook_ids': facebook_ids()
        })


class EPower(View):
    def get(self, request):
        return render(request, 'pages/epower.html', {
            'deal_name': "E-Power",
            'discount_code': "E-Power",
            'paypal_ID': "WN65U5JL597G2"
        })


class FacebookEN(View):
    def get(self, request):
        country = get_ip(request)
        if(country == 'VN'):
            page_template = 'promo_campaigns/new_holiday_vn_template.html'
            paypal_code = "XJMSSCHS29P46"
        # elif(country == 'JP'):
        # 	page_template = 'promo_campaigns/new_holiday_template.html'
        else:
            page_template = 'promo_campaigns/new_holiday_template.html'
        return render(request, page_template, {
            'deal_name': "Facebook",
            'discount_code': "FacebookSpecialEN",
            'pixel_id': '212966222830033',
            'paypal_code': "USREVDKDKHTP4",
            'facebook_ids': facebook_ids()
        })


class FacebookVN(View):
    def get(self, request):
        page_template = 'promo_campaigns/new_holiday_vn_template.html'
        return render(request, page_template, {
            'deal_name': "Facebook",
            'discount_code': "FacebookSpecialVN",
            'pixel_id': '212966222830033',
            'paypal_code': "XJMSSCHS29P46",
            'facebook_ids': facebook_ids()
        })


class HolidaySpecial(View):
    def get(self, request):
        country = get_ip(request)
        online_code = ""
        if (country == 'VN') or request.LANGUAGE_CODE == 'vi':
            page_template = 'promo_campaigns/new_holiday_vn_template.html'
            paypal_code = "V47VX83XVKDWN"
            discount_code = "HolidaySpecialVN"
            online_code = "EMAVIHO"
        elif(country == 'JP') or request.LANGUAGE_CODE == 'ja':
            page_template = 'promo_campaigns/special_jp_template.html'
            paypal_code = "KHGY4WWGH84LW"
            discount_code = "HolidaySpecialJP"
        elif(country == 'IN'):
            page_template = 'promo_campaigns/new_holiday_template.html'
            paypal_code = "RL83BSD4VJQZU"
            discount_code = "HolidaySpecialIN"
        elif(country == "TH"):
            page_template = "promo_campaigns/new_holiday_template.html"
            paypal_code = "XRHWN6VJJQ448"
            discount_code = "HolidaySpecialTH"
        else:
            if(country == 'US'):
                paypal_code = 'CGEZT46TV7V26'
                discount_code = "HolidaySpecialUS"
            else:
                paypal_code = "UYLT2LMLEB4XQ"
                discount_code = "HolidaySpecialEN"
            page_template = 'promo_campaigns/new_holiday_template.html'
        logger.info("User visit landing page Holiday special from country {}, Paypal code: {}".format(
            country, paypal_code))
        return render(request, page_template, {
            'pixel_id': "1932551870109661",
            'deal_name': "Holiday Special",
            'online_code': online_code,
            'discount_code': discount_code,
            'paypal_code': paypal_code,
            'facebook_ids': facebook_ids(),
            'country': country
        })


class HolidaySpecialVN(View):
    def get(self, request):
        page_template = 'promo_campaigns/new_holiday_vn_template.html'
        return render(request, page_template, {
            'pixel_id': "1932551870109661",
            'deal_name': "Holiday Special",
            'discount_code': "HolidaySpecialVN",
            'online_code': "EMAVIHO",
            'paypal_code': "V47VX83XVKDWN",
            'facebook_ids': facebook_ids()
        })


class Singles(View):
    def get(self, request):
        return render(request, 'promo_campaigns/single_special_template.html', {
            'deal_name': "Just For You",
            'discount_code': "SINGLES",
            'paypal_code': "ZJS66949GZRGS",
            'offer_valid': "OFFER VALID FOR 11/11",
            'special_bogo_display': 'none !important;',
            'buy_lifetime_get_3_month_display': 'none !important;',
            'bogo_display': 'none !important;',
            'campaign_img': 'block !important'
        })


class SinglesVN(View):
    def get(self, request):
        return render(request, 'promo_campaigns/single_special_vn_template.html', {
            'deal_name': "Just For You",
            'discount_code': "SINGLES",
            'paypal_code': "ZJS66949GZRGS",
            'special_bogo_display': 'none !important;',
            'buy_lifetime_get_3_month_display': 'none !important;',
            'bogo_display': 'none !important;',
            'campaign_img': 'block !important',
            'offer_valid_vn': "11/11",
        })


class SpecialOffer(View):
    def get(self, request):
        return render(request, 'promo_campaigns/holidayspecial_template.html', {
            'deal_name': "Just For You",
            'discount_code': "SPECIALOFFER",
            'congrats_msg': "Congratulations!",
            'paypal_code': "ZHG5GCLX5CG54",
            'offer_valid': "OFFER VALID FOR 48 HOURS",
            'special_bogo_display': 'none !important;',
            'buy_lifetime_get_3_month_display': 'none !important;',
            'bogo_display': 'none !important;',
            'campaign_img': 'none !important'
        })


class SuperSale(View):
    def get(self, request):
        country = get_ip(request)
        if(country == 'VN'):
            page_template = 'promo_campaigns/new_holiday_vn_template.html'
        elif(country == 'JP'):
            page_template = 'promo_campaigns/special_jp_template.html'
        else:
            page_template = 'promo_campaigns/new_holiday_template.html'
        return render(request, page_template, {
            'pixel_id': "1932551870109661",
            'deal_name': "Elsa Super Sale",
            'discount_code': "ElsaSuperSaleEN",
            'paypal_code': "J7JHVNTAFY4YS",
            'facebook_ids': facebook_ids()
        })


class SuperSaleVN(View):
    def get(self, request):
        page_template = 'promo_campaigns/new_holiday_vn_template.html'
        return render(request, page_template, {
            'pixel_id': "1932551870109661",
            'deal_name': "Elsa Super Sale",
            'discount_code': "ElsaSuperSaleVN",
            'paypal_code': "J7JHVNTAFY4YS",
            'facebook_ids': facebook_ids()
        })


class WelcomeSpecialEN(View):
    def get(self, request):
        country = get_ip(request)
        online_code = ""
        if(country == 'VN') or request.LANGUAGE_CODE == 'vi':
            page_template = 'promo_campaigns/new_holiday_vn_template.html'
            paypal_code = "VGLGFYH7UBDLW"
            online_code = "EMAVIWE"
        elif(country == 'JP') or request.LANGUAGE_CODE == 'ja':
            page_template = 'promo_campaigns/special_jp_template.html'
            paypal_code = "V5P6ARL85JTXC"
        elif(country == 'IN'):
            page_template = 'promo_campaigns/new_holiday_template.html'
            paypal_code = "SPMCT5SJFDGKN"
        elif(country == "TH"):
            page_template = 'promo_campaigns/new_holiday_template.html'
            paypal_code = "VXCNXYXD6Q36L"
        else:
            page_template = 'promo_campaigns/new_holiday_template.html'
            paypal_code = "87BYPUDQQW4H2"
        logger.info("User visit landing page Welcome special from country {}".format(country))
        return render(request, page_template, {
            'pixel_id': "1932551870109661",
            'deal_name': "Welcome",
            'discount_code': "WelcomeSpecial",
            'paypal_code': paypal_code,
            'online_code': online_code,
            'country': country,
            'facebook_ids': facebook_ids()
        })

###################### END DISCOUNT CAMPAIGNS ############g##########################


# JOBS PAGES
class Backend(View):
    def get(self, request):
        return render(request, 'jobs/backend.html')


class DevOps(View):
    def get(self, request):
        return render(request, 'jobs/devops.html')


class QAEngineer(View):
    def get(self, request):
        return render(request, 'jobs/qa.html')


class BrandCommunication(View):
    def get(self, request):
        return render(request, 'jobs/brand_communication.html')


class FullStack(View):
    def get(self, request):
        return render(request, 'jobs/fullstack.html')


class IOS(View):
    def get(self, request):
        return render(request, 'jobs/ios.html')


class IntegrationAndroid(View):
    def get(self, request):
        return render(request, 'jobs/integration_android.html')


class IntegrationBackend(View):
    def get(self, request):
        return render(request, 'jobs/integration_backend.html')


class JPCountryManager(View):
    def get(self, request):
        return render(request, 'jobs/japanese_country_manager.html')


class JuniorBackend(View):
    def get(self, request):
        return render(request, 'jobs/junior_backend.html')


class JuniorFrontend(View):
    def get(self, request):
        return render(request, 'jobs/junior_frontend.html')


class PerformanceMarketing(View):
    def get(self, request):
        return render(request, 'jobs/performance_marketing.html')


class SeniorDesigner(View):
    def get(self, request):
        return render(request, 'jobs/senior_designer.html')


class SeniorIOS(View):
    def get(self, request):
        return render(request, 'jobs/senior-ios.html')


class SP(View):
    def get(self, request):
        return render(request, 'jobs/sp.html')


class SSP(View):
    def get(self, request):
        return render(request, 'jobs/ssp.html')


class TelesalesExec(View):
    def get(self, request):
        return render(request, 'jobs/telesales_exec.html')


class VP(View):
    def get(self, request):
        return render(request, 'jobs/vp-engineer.html')


# Dan Hauer Templates (with 1-month, no 6-month)
# class DanHauer(View):
# 	def get(self, request):
# 		return render(request, 'pages/danHauer.html', {
# 		"name": "Dan Hauer",
# 		"discount_code": "DanHauer",
# 		"paypal_ID": "QV7Y7JSUVNRXE",
# 		'overlay_display': 'block !important',
# 		'special_bogo_display': 'none !important;',
# 		'buy_lifetime_get_3_month_display': 'none !important;',
# 		'bogo_display': "none !important;"
# 		})
class APC(View):
    def get(self, request):
        return render(request, 'pages/misslan_template.html', {
            "name": "APC",
            "discount_code": "APC",
            "paypal_ID": "JPYP47ZF8Z7CN",  # shopping cart
            "discount": "20%",
        })


class ASEM(View):
    def get(self, request):
        return render(request, 'pages/misslan_template.html', {
            "name": "ASEMLINK",
            "discount_code": "ASEMLINK",
            "paypal_ID": "Z7YXU5KKQ4MSQ",  # shopping cart
        })


class Ayni(View):
    def get(self, request):
        return render(request, 'promo_campaigns/japan_template_newprice.html', {
            "name": "AYNI",
            "discount_code": "AYNI",
            # "paypal_ID": "6VRYBU24T8T62", #shopping cart
            "paypal_ID": "2F66Y5PC32RPY",  # buy now
        })


class BacDuong(View):
    def get(self, request):
        return render(request, 'pages/misslan_template.html', {
            "name": "Bac Duong",
            "discount_code": "BacDuong",
            "paypal_ID": "F6G98ETB3NW66",  # shopping cart
            "paypal_ID": "AH83J62JZMZHQ",  # buy now
        })


class Brazil(View):
    def get(self, request):
        return render(request, 'promo_campaigns/english_template_newprice.html', {
            "name": "Hilas Costas",
            "discount_code": "BRAZIL",
            "paypal_ID": "BY3YB7WZ5WL5G",  # buy noww
        })


class CoQuynh(View):
    def get(self, request):
        return render(request, 'pages/misslan_template.html', {
            "name": "Co Quynh",
            "discount_code": "CoQuynh",
            "paypal_ID": "SFAP8SWFGBNBG",  # buy now
        })


class DreamPlex(View):
    def get(self, request):
        return render(request, 'pages/misslan_template.html', {
            "name": "DreamPlex",
            "discount_code": "DreamPlex",
            "paypal_ID": "VDTJ9GDLPDLB8",  # shopping cart
            "discount": "10%",
        })


class ECCYL(View):
    def get(self, request):
        return render(request, 'pages/misslan_template.html', {
            "name": "ECCYL",
            "discount_code": "ECCYL",
            "paypal_ID": "XUSW2C2HHRAYL",  # buy now
        })


class EnglishVlog(View):
    def get(self, request):
        return render(request, 'pages/misslan_template.html', {
            "name": "EnglishVlog",
            "discount_code": "EnglishVlog",
            "paypal_ID": "MQPG37485YVKE",  # buy now
        })


class FptDay(View):
    def get(self, request):
        return render(request, 'pages/misslan_template.html', {
            "name": "Elsa",
            "discount_code": "FPTDAY",
            # "paypal_ID": "EWHE95J5VH9NY", #shopping cart
            "paypal_ID": "7R5YZNCS796RL",  # buy now
        })


class FreeShare(View):
    def get(self, request):
        return render(request, 'pages/misslan_template.html', {
            "name": "Free Share",
            "discount_code": "FREESHARE",
            "paypal_ID": "JEUL2KKQTHXUU",  # buy now
        })


class HoaVan(View):
    def get(self, request):
        return render(request, 'pages/misslan_template.html', {
            "name": "Hoa Van",
            "discount_code": "HoaVan",
            # "paypal_ID": "WDNRXMJ47U4T2", #shopping cart
            "paypal_ID": "6UWD9Y2KZGCEE",  # buy now
        })


class HocTiengAnhTronDoi(View):
    def get(self, request):
        return render(request, 'pages/misslan_template.html', {
            "name": "Hoctienganhtrondoi",
            "discount_code": "Hoctienganhtrondoi",
            "paypal_ID": "94DB85ZL4ECSN",  # buy now
        })


class TiengAnhCoThuy(View):
    def get(self, request):
        return render(request, 'pages/misslan_template.html', {
            "name": "Tieng anh Co Thuy with ELSA",
            "discount_code": "tienganhcothuy",
            "paypal_ID": "UXK6S843YC7BE",  # buy now
        })


class Huongmysheo(View):
    def get(self, request):
        return render(request, 'pages/huongmysheo.html', {
            "deal_name": "Huong Mysheo",
            "discount_code": "Huongmysheo",
            "paypal_ID": "CVZHBBDYYJXLE",  # old paypal account
        })


class IDP(View):
    def get(self, request):
        return render(request, 'pages/misslan_template.html', {
            "name": "IDP",
            "congrats_msg": "Congratulations!",
            "discount_code": "IDP",
            "paypal_ID": "CUUN5TZGPQYU8",  # automated buy nowx at payment@elsanow.io
            "vn_congrats_message": "none !important",
        })


class IELTS(View):
    def get(self, request):
        return render(request, 'pages/misslan_template.html', {
            "name": "TU HOC IELTS 9.0",
            "congrats_msg": "Congratulations!",
            "discount_code": "IELTS",
            "paypal_ID": "MJ6GRNQ4RR6K6",  # automated buy nowx at payment@elsanow.io
            "vn_congrats_message": "none !important",
        })


class MaxIP(View):
    def get(self, request):
        return render(request, 'pages/misslan_template.html', {
            "name": "MAXIP",
            "congrats_msg": "Congratulations!",
            "discount_code": "MAXIP",
            "paypal_ID": "3G2VBYDY9M7AG",  # automated buy nowx at payment@elsanow.io
            "vn_congrats_message": "none !important",
        })


class NhatNgheTinh(View):
    def get(self, request):
        try:
            facebook_adset = request.GET.get('utm_medium', '')
        # logger.debug("facebook_adset/", type(facebook_adset), facebook_adset)
        except Exception as e:
            logger.debug("try getting utm_medium failed: ", e)
            facebook_adset = " "

        source = request.GET.get('utm_source', '')
        campaign = request.GET.get('utm_campaign', '')
        logger.info(
            "User visit affiliate page NhatNgheTinh from adset: {} - source: {} - campaign: {}".format(facebook_adset, source,
                                                                                                       campaign))
        return render(request, 'vn/new_index.html', {"facebook_adset": facebook_adset,
                                                     "source": source,
                                                     "campaign": campaign,
                                                     "lead_source": "thaygiaoThuong",
                                                     "discount_code": "TELVI"
                                                     })


class CleverSun(View):
    def get(self, request):
        return render(request, 'pages/misslan_template.html', {
            "name": "CLEVERSUN",
            "congrats_msg": "Congratulations!",
            "discount_code": "CLEVERSUN",
            "paypal_ID": "EMPCCK7W34D5N",  # automated buy nowx at payment@elsanow.io
            "vn_congrats_message": "none !important",
        })


class Clbsv(View):
    def get(self, request):
        return render(request, 'pages/misslan_template.html', {
            "name": "CLBSV",
            "congrats_msg": "Congratulations!",
            "discount_code": "CLBSV",
            "paypal_ID": "MJ6GRNQ4RR6K6",  # automated buy nowx at payment@elsanow.io
            "vn_congrats_message": "none !important",
        })


class KennyN(View):
    def get(self, request):
        return render(request, 'pages/misslan_template.html', {
            "name": "Kenny N",
            "discount_code": "KennyN",
            # "paypal_ID": "2V2ZDD2XR6EPN", #shopping cart
            "paypal_ID": "NGSTJXJTHSLQC",  # buy now
        })


class KhuyenHoc(View):
    def get(self, request):
        return render(request, 'pages/misslan_template.html', {
            "name": "IELTS - HP ACADEMY",
            "discount_code": "KHUYENHOC",
            # "paypal_ID": "2V2ZDD2XR6EPN", #shopping cart
            "paypal_ID": "LFHPN2CHBDJT4",  # buy now
        })


class LeKha(View):
    def get(self, request):
        return render(request, 'pages/misslan_template.html', {
            "name": "LEKHAMART",
            "discount_code": "LEKHAMART",
            "paypal_ID": "MMX6LFTV9S9FU",  # buy now
        })


class MoonESL(View):
    def get(self, request):
        return render(request, 'pages/misslan_template.html', {
            "name": "Moon ESL",
            "discount_code": "MoonESL",
            # "paypal_ID": "EHSNW95MCPGG2", #shopping cart
            "paypal_ID": "7TXDFAHVWWN3S",  # buy now
        })


class SieuToc(View):
    def get(self, request):
        return render(request, 'pages/misslan_template.html', {
            "name": "Hoc Tieng Anh Sieu Toc",
            "discount_code": "SieuToc",
            # "paypal_ID": "BLAE96TWP7Z3G",
            "paypal_ID": "RFYJHXD4HRQWY",  # buy now
        })


class ThayNam(View):
    def get(self, request):
        return render(request, 'pages/misslan_template.html', {
            "name": "Thay Nam Tieng Anh",
            "discount_code": "ThayNam",
            # "paypal_ID": "LK6R64STJARBS", #shopping cart
            "paypal_ID": "2V3RFXTJELSMC",  # buy now
            # 'bogo_display': "none !important;"
        })


class TriangleEnglish(View):
    def get(self, request):
        return render(request, 'pages/misslan_template.html', {
            "name": "Triangle English",
            "discount_code": "TriangleEnglish",
            # "paypal_ID": "SBF69NPFGWCYY", #shopping cart
            "paypal_ID": "E3BF2TBL98D74",  # buy now
        })


class TuVung(View):
    def get(self, request):
        return render(request, 'pages/misslan_template.html', {
            "name": "Tu Vung Cot Loi",
            "discount_code": "TVCL",
            "paypal_ID": "J9H3E9G6UHN9U",  # buy now
        })


class Wao(View):
    def get(self, request):
        return render(request, 'pages/misslan_template.html', {
            "name": "WAO",
            "discount_code": "WAO",
            # "paypal_ID": "2V2ZDD2XR6EPN", #shopping cart
            "paypal_ID": "RARHG84AYKU68",  # buy now
        })


class WeleVN(View):
    def get(self, request):
        return render(request, 'pages/misslan_template.html', {
            "name": "WELEVN",
            "discount_code": "WELEVN",
            "paypal_ID": "WKFM9FY7GPBHY",  # buy now
        })


class QuynhAnh(View):
    def get(self, request):
        return render(request, 'pages/misslan_template.html', {
            "name": "Quynh Anh Vu",
            "discount_code": "hoclieumo",
            "paypal_ID": "DZKHJ7SD728H4",  # buy now
        })

# different price


class VanTran(View):
    def get(self, request):
        return render(request, 'pages/vantran.html')

# MISS LAN Templates (with 6-month, no 1-month


class BetterYou(View):
    def get(self, request):
        return render(request, 'pages/misslan_template.html', {
            "name": "BETTERYOU",
            # "bogo_display": "block !important",
            "discount_code": "BETTERYOU",
            # "offer_valid" : "14/07 - 23/07",
            # "offer_valid_en": "07/14 - 07/23",
            "paypal_ID": "WBKSMJGGJX8CA",  # automated payment@elsanow.io
            # "paypal_ID": "Z8NMNFZQK3K2L", #vu@elsanow.io, buynow
        })


class ChiNguyen(View):
    def get(self, request):
        return render(request, 'pages/misslan_template.html', {
            "name": "Chi Nguyen",
            "discount_code": "ChiNguyen",
            # "paypal_ID": "H8S7UUJ67WH38",
            "paypal_ID": "EWYQ2FANK8MVQ",  # buy now
        })


class Cindy(View):
    def get(self, request):
        return render(request, 'pages/misslan_template.html', {
            "name": "Cindy",
            "discount_code": "Cindy",
            # "paypal_ID": "3HZE5MVAYUPYN", #shopping cart
            "paypal_ID": "4SU3RQB97PNL8"
        })


class CongBui(View):
    def get(self, request):
        return render(request, 'pages/misslan_template.html', {
            "name": "Cong Bui",
            "discount_code": "CongBui",
            # "paypal_ID": "9NMD73X335EPA", #shopping cart
            "paypal_ID": "CNZDNR9KSWM22",  # buy now
        })


class HaBac(View):
    def get(self, request):
        return render(request, 'pages/misslan_template.html', {
            "name": "Ha Bac",
            "discount_code": "HABAC",
            "paypal_ID": "G8B84TLX97HS2",  # buy now
        })


class HaoTruong(View):
    def get(self, request):
        return render(request, 'pages/misslan_template.html', {
            "name": "Hao Truong",
            "discount_code": "HaoTruong",
            # "paypal_ID": "K5QS4J2SZMZCJ",
            "paypal_ID": "6FW5PN42RY5PS",  # buy now
        })


class HienHo(View):
    def get(self, request):
        return render(request, 'pages/misslan_template.html', {
            "name": "Hien Ho",
            "discount_code": "HienHo",
            "paypal_ID": "D63H7PGX5CWP",  # old account
        })


class HocTiengAnhNhanh(View):
    def get(self, request):
        return render(request, 'pages/misslan_template.html', {
            "name": "Hoc Tieng Anh Nhanh",
            "discount_code": "dosuong",
            "paypal_ID": "AWKGQ3ELQR75A",  # old account
        })


class JaxTina(View):
    def get(self, request):
        return render(request, 'pages/jaxtina.html', {
            "name": "Jaxtina",
            "discount_code": "jaxtina",
            # "paypal_ID": "ES6A8745HCP46" #shopping cart
            "paypal_ID": "SN8QHXS9SJRPS"  # buy now
        })


class KevinKien(View):
    def get(self, request):
        return render(request, 'pages/misslan_template.html', {
            "name": "Kevin Kien",
            "discount_code": "KevinKien",
            # "paypal_ID": "6VRYBU24T8T62", #shopping cart
            "paypal_ID": "TPVM4FVNN2KHE",  # buy now
        })


class Kinyuunikki(View):
    def get(self, request):
        return render(request, 'promo_campaigns/japan_template_newprice.html', {
            "name": "Kinyuunikki",
            "discount_code": "kinyuunikki",
            # "paypal_ID": "6VRYBU24T8T62", #shopping cart
            "paypal_ID": "ZSM9E76D27FYS",  # buy now
        })


class LearnWithTom(View):
    def get(self, request):
        return render(request, 'pages/misslan_template.html', {
            "name": "Learn With Tom",
            "discount_code": "LEARNWITHTOM",
            "paypal_ID": "CQZADFVXWB4HU",  # buy now
        })


class MaiLam(View):
    def get(self, request):
        return render(request, 'pages/misslan_template.html', {
            "name": "Mai Lam",
            "discount_code": "mailam_bestforyou",
            "paypal_ID": "BSXRQ2WQ6G83L",  # buy now
        })


class MikaringoJuice(View):
    def get(self, request):
        return render(request, 'promo_campaigns/english_template_newprice.html', {
            "name": "Mikaringo Juice",
            "discount_code": "MIKARINGOJUICE",
            "paypal_ID": "D9YK9T9JVD3VA",  # buy now
        })


class MissLan(View):
    def get(self, request):
        return render(request, 'pages/misslan_template.html', {
            "name": "Miss Lan",
            "discount_code": "talk2misslan",
            # "paypal_ID": "QSWC72MNENPWA", #shopping cart
            "paypal_ID": "8JUX86JK3X932",  # buy now
        })


class MyNguyen(View):
    def get(self, request):
        return render(request, 'pages/misslan_template.html', {
            "name": "My Nguyen",
            "discount_code": "MyNguyen",
            # "paypal_ID": "J7A77H2MD7ZZ8",
            "paypal_ID": "XWUEBGJYU8DYQ",  # buy now
        })


class NgocBach(View):
    def get(self, request):
        return render(request, 'pages/misslan_template.html', {
            "name": "Ngoc Bach",
            "discount_code": "NGOCBACH",
            # "paypal_ID": "KZJBS9LPKUFUG", #add to cart
            "paypal_ID": "ZT74EVXT8JB22",  # buy now
        })


class NgoDat(View):
    def get(self, request):
        return render(request, 'pages/misslan_template.html', {
            "name": "Dat Ngo with ELSA",
            "discount_code": "ngotongminhdat",
            "paypal_ID": "MJG42MHQ9Q3KG",  # buy now
        })


class NhiTran(View):
    def get(self, request):
        return render(request, 'pages/misslan_template.html', {
            "name": "Nhi Tran",
            "discount_code": "NhiTran",
            # "paypal_ID": "5X7984NERRZ22", #shopping cart
            "paypal_ID": "ARB3H3KWRXW9E",  # buy now
        })


class NoiChuan(View):
    def get(self, request):
        return render(request, 'pages/misslan_template.html', {
            "name": "Tu Hoc Noi Chuan Giong My",
            "discount_code": "tu-hoc-noi-chuan-giong-my",
            # "paypal_ID": "3G9PT3J9N53DU", #shopping cart
            "paypal_ID": "TBULNHTDUBQ92",  # buy now
        })


class OpenM(View):
    def get(self, request):
        return render(request, 'pages/misslan_template.html', {
            "name": "OPENM",
            "discount_code": "OPENM",
            "paypal_ID": "D8FZJ5KRZ98QG",  # vu@elsanow.io
        })


class PhatNguyen(View):
    def get(self, request):
        return render(request, 'pages/misslan_template.html', {
            "name": "PHAT NGUYEN",
            "discount_code": "PHATNGUYEN",
            "paypal_ID": "R2Y3J8N27DCDC",
        })


class PhucNguyen(View):
    def get(self, request):
        return render(request, 'pages/misslan_template.html', {
            "name": "PHUC NGUYEN",
            "discount_code": "PHUCNGUYEN",
            "paypal_ID": "7QVQZTDGU4HH4",
        })


class SeanLaurence(View):
    def get(self, request):
        return render(request, 'pages/misslan_template.html', {
            "name": "Sean Laurence",
            "discount_code": "laurence.sean",
            # "paypal_ID": "TVE9U9UGTAMUU", #shopping cart
            "paypal_ID": "F89UBURUPW9B8",  # buy now
        })


class Singapore(View):
    def get(self, request):
        return render(request, 'pages/misslan_template.html', {
            "name": "Singapore",
            "discount_code": "ELSASINGAPORE",
            # "paypal_ID": "TVE9U9UGTAMUU", #shopping cart
            "paypal_ID": "JAREFM6GFTG62",  # buy now
        })


class ThaiDinh(View):
    def get(self, request):
        return render(request, 'pages/misslan_template.html', {
            "name": "Thai Dinh",
            "discount_code": "ThaiDinh",
            # "paypal_ID": "AQB7CJK99ANPL", #shopping cart
            "paypal_ID": "9GUGN5LFR93GA",  # buy now

        })


class ThanhLam(View):
    def get(self, request):
        return render(request, 'pages/misslan_template.html', {
            "name": "Thanh Lam",
            "discount_code": "ThanhLam",
            # "paypal_ID": "MT78WZU2Z63C8", #shopping cart
            "paypal_ID": "ARB3H3KWRXW9E",  # buy now
        })


class TrangDang(View):
    def get(self, request):
        return render(request, 'pages/misslan_template.html', {
            "name": "Trang Dang",
            "discount_code": "TrangDang",
            # "paypal_ID": "KZJBS9LPKUFUG", #add to cart
            "paypal_ID": "AHWZNSJZM7EY8",  # buy now
        })


class TrucQuynh(View):
    def get(self, request):
        return render(request, 'pages/misslan_template.html', {
            "name": "Truc Quynh",
            "discount_code": "TRUCQUYNH",
            "paypal_ID": "EN8D48XKH3JH2",  # buy now
        })


class Willielts(View):
    def get(self, request):
        return render(request, 'pages/misslan_template.html', {
            "name": "Will IELTS",
            "discount_code": "willielts",
            # "paypal_ID": "HFPSGEK5XCTG2", #shopping cart
            "paypal_ID": "SAL9TQAE98Y4J",  # buy now
        })


class Vacc(View):
    def get(self, request):
        return render(request, 'pages/misslan_template.html', {
            "name": "VACC2017",
            "discount_code": "VACC2017",
            # "paypal_ID": "6LKUCWGRJFHUU", #shopping cart
            "paypal_ID": "KTN2WAY2AKUSQ",  # buy now
        })


class VietLuan(View):
    def get(self, request):
        return render(request, 'pages/misslan_template.html', {
            "name": "Hotrovietluan with ELSA",
            "discount_code": "HOTROVIETLUAN",
            "paypal_ID": "VCHWCFV6Y89B4",  # buy now
        })


class UCAN(View):
    def get(self, request):
        return render(request, 'pages/misslan_template.html', {
            "name": "UCAN",
            "discount_code": "UCAN",
            # "paypal_ID": "8D7XNDNMAZGNY", #shopping cart
            "paypal_ID": "KG4ANL29YBQSU",  # buy now
        })

# English Templates


class Choimirai(View):
    def get(self, request):
        return render(request, 'pages/choimirai.html', {
            "name": "The Choimirai Company",
            "discount_code": "Choimirai",
            # "paypal_ID": "VJGDJ9NH66Y76", # 10off button, shopping cart
            # "paypal_ID": "HM5EG6FMMJEU8" 	# regular button, shopping cart, payment@elanow.io
            "paypal_ID": "5F99H7SZ9EEJA",  # regular button, shopping cart, vu@elsanow.io
        })


class MakeEasierYourLearning(View):
    def get(self, request):
        return render(request, 'promo_campaigns/english_template_newprice.html', {
            "name": "Make Easier Your Learning",
            "discount_code": "makeeasieryourlearning",
            # "paypal_ID": "XEQBKYSNMDYB4", #shopping cart
            "paypal_ID": "8XP2P3H4A6M2J",  # buy now
        })


class Mutsuo(View):
    def get(self, request):
        return render(request, 'promo_campaigns/special_jp_template.html', {
            'deal_name': "E-E-LEARNING",
            'discount_code': "EELEARNING",
            'paypal_code': "2TUDGGLRH44YE",
            'special_bogo_display': 'none !important;',
            'facebook_ids': facebook_ids()
        })


class NikPeachey(View):
    def get(self, request):
        return render(request, 'promo_campaigns/english_template_newprice.html', {
            "name": "Nik Peachey",
            "discount_code": "NikPeachey",
            # "paypal_ID": "8U2ZCGL62A68E", #shopping cart
            "paypal_ID": "Q272QVEGQ8SB8",  # buy now
        })


class Phil(View):
    def get(self, request):
        return render(request, 'promo_campaigns/english_chinese_template.html', {
            "name": "English Excellence",
            "buy_one_year_get_three_month": "none !important",
            "offer_valid": "5/28 - 06/03",
            "discount_code": "EE",
            # "paypal_ID": "ZYHCD4FJEUXUA", #shopping cart
            "paypal_ID": "Z8TNPR8APNG9G",  # buy now
            "influencer_logo_img": "EE-Logo"
        })


class SantaBanta(View):
    def get(self, request):
        return render(request, 'promo_campaigns/english_template_newprice.html', {
            "name": "Santabanta",
            "discount_code": "SANTABANTA",
            "paypal_ID": "88T7L55M3UPBY",  # buy now
        })


class TechboxHindi(View):
    def get(self, request):
        return render(request, 'promo_campaigns/english_template_newprice.html', {
            "name": "Techbox Hindi",
            "discount_code": "TECHBOXHINDI",
            "paypal_ID": "WVRS44ZC6GJA2",  # buy now
        })


class ToFluency(View):
    def get(self, request):
        return render(request, 'promo_campaigns/english_template_newprice.html', {
            "name": "To Fluency",
            "discount_code": "TOFLUENCY",
            # "paypal_ID": "TGU93G5JKFUGC", #shopping cart
            "paypal_ID": "453CPF69MB5WS",  # buy now
        })


class Aesla(View):
    def get(self, request):
        return render(request, 'pages/aesla.html')


class BanCuaHa(View):
    def get(self, request):
        return render(request, 'pages/bancuaha.html')


# class OnlineFriday(View):
# 	def get(self, request):
# 		return render(request, 'promo_campaigns/threeMemberships_template.html', {
# 		"name": "Elsa",
# 		"discount_code": "ElsaOF2017",
# 		"paypal_ID": "KFE4BW79CNENY"
# 		})

class YolaCamp(View):
    def get(self, request):
        return render(request, 'pages/yola.html')

# class MSLiveStream(View):
# 	def get(self, request):
# 		return render(request, 'pages/livestream.html')


class AmericanAccentCourse(View):
    def get(self, request):
        return render(request, 'pages/AmericanAccentCourse.html')


class EnglishFluently(View):
    def get(self, request):
        return render(request, 'pages/speakEnglishFluently.html')


class GoogleSearch(View):
    def get(self, request):
        return render(request, 'pages/googlec7e62fe3a5ce64c9.html')


class VnStartUp(View):
    def get(self, request):
        return render(request, 'promo_campaigns/single_special_template.html', {
            'paypal_ID': 'DPRBABWD5EP5U',
            'offer_valid': "OFFER VALID FOR 11/11",
            'special_bogo_display': 'none !important;',
            'buy_lifetime_get_3_month_display': 'none !important;',
            'bogo_display': 'none !important;',
            'campaign_img': 'block !important'
        })


class ElsaVNPMax(View):
    def get(self, request):
        try:
            facebook_adset = request.GET.get('utm_medium')
        except Exception as e:
            logger.debug("try getting utm_medium failed: ", e)
            facebook_adset = " "
        source = request.GET.get('utm_source')
        campaign = request.GET.get('utm_campaign')
        term = request.GET.get('utm_term')
        content = request.GET.get('utm_content')

        return render(request, 'vn/vn_pmax.html', {"facebook_adset": facebook_adset,
                                                   "source": source,
                                                   "campaign": campaign,
                                                   "lead_source": "PMAX",
                                                   "term": term,
                                                   "content": content
                                                   })


class ElsaVNAT(View):
    def get(self, request):
        try:
            facebook_adset = request.GET.get('utm_medium')
        except Exception as e:
            logger.debug("try getting utm_medium failed: ", e)
            facebook_adset = " "

        source = request.GET.get('utm_source')
        campaign = request.GET.get('utm_campaign')
        term = request.GET.get('utm_term')
        content = request.GET.get('utm_content')
        return render(request, 'vn/vn_at.html', {"facebook_adset": facebook_adset,
                                                 "source": source,
                                                 "campaign": campaign,
                                                 "lead_source": "AT",
                                                 "discount_code": "TELVI",
                                                 "term": term,
                                                 "content": content
                                                 })


class ElsaVNChinMedia(View):
    def get(self, request):
        try:
            facebook_adset = request.GET.get('utm_medium')
        except Exception as e:
            logger.debug("try getting utm_medium failed: ", e)
            facebook_adset = " "

        source = request.GET.get('utm_source')
        campaign = request.GET.get('utm_campaign')
        term = request.GET.get('utm_term')
        content = request.GET.get('utm_content')
        return render(request, 'vn/vn_chin_media.html', {"facebook_adset": facebook_adset,
                                                         "source": source,
                                                         "campaign": campaign,
                                                         "term": term,
                                                         "content": content,
                                                         "lead_source": "CHIN_MEDIA"
                                                         })


class ElsaVNSPECIAL(View):
    def get(self, request):
        try:
            facebook_adset = request.GET.get('utm_medium', '')
            # logger.debug("facebook_adset/", type(facebook_adset), facebook_adset)
        except Exception as e:
            logger.debug("try getting utm_medium failed: ", e)
            facebook_adset = " "

        source = request.GET.get('utm_source', '')
        campaign = request.GET.get('utm_campaign', '')
        term = request.GET.get('utm_term')
        content = request.GET.get('utm_content')
        logger.info("User visit landing page vn-special from adset: {} - source: {} - campaign: {} - term: {} - content: {}".format(facebook_adset, source,
                                                                                                                                    campaign, term, content))
        return render(request, 'vn/vn_alternate_options.html', {"facebook_adset": facebook_adset,
                                                                "source": source,
                                                                "campaign": campaign,
                                                                "content": content,
                                                                "term": term,
                                                                "lead_source": "LP2"
                                                                })


class ElsaVNSPECIALPMAX(View):
    def get(self, request):
        try:
            facebook_adset = request.GET.get('utm_medium')
            # logger.debug("facebook_adset/", type(facebook_adset), facebook_adset)
        except Exception as e:
            logger.debug("try getting utm_medium failed: ", e)
            facebook_adset = " "

        source = request.GET.get('utm_source')
        campaign = request.GET.get('utm_campaign')
        term = request.GET.get('utm_term')
        content = request.GET.get('utm_content')
        return render(request, 'vn/vn_pmax_special.html', {"facebook_adset": facebook_adset,
                                                           "source": source,
                                                           "campaign": campaign,
                                                           "content": content,
                                                           "term": term,
                                                           "lead_source": "PMAX"
                                                           })


class ElsaVNSPECIALCHIN(View):
    def get(self, request):
        try:
            facebook_adset = request.GET.get('utm_medium')
            # logger.debug("facebook_adset/", type(facebook_adset), facebook_adset)
        except Exception as e:
            logger.debug("try getting utm_medium failed: ", e)
            facebook_adset = " "

        source = request.GET.get('utm_source')
        campaign = request.GET.get('utm_campaign')
        term = request.GET.get('utm_term')
        content = request.GET.get('utm_content')
        return render(request, 'vn/vn_chin_special.html', {"facebook_adset": facebook_adset,
                                                           "source": source,
                                                           "campaign": campaign,
                                                           "content": content,
                                                           "term": term,
                                                           "lead_source": "CHIN_MEDIA"
                                                           })


class Son(View):
    def get(self, request):
        return render(request, 'promo_campaigns/english_template_newprice.html', {'paypal_ID': '36P4YHTQQY4XE'})


class RegularPayment(View):
    def get(self, request):
        return render(request, 'pages/thankyou.html')


class ElsaVN(View):
    template = 'vn/new_index.html'
    lead_source = "LP1"

    def get(self, request):
        try:
            facebook_adset = request.GET.get('utm_medium', '')
            # logger.debug("facebook_adset/", type(facebook_adset), facebook_adset)
        except Exception as e:
            logger.debug("try getting utm_medium failed: ", e)
            facebook_adset = " "

        source = request.GET.get('utm_source', '')
        campaign = request.GET.get('utm_campaign', '')
        term = request.GET.get('utm_term')
        content = request.GET.get('utm_content')
        logger.info("User visit landing page VN from adset: {} - source: {} - campaign: {} - term: {} - content: {}".format(
            facebook_adset, source, campaign, term, content)
        )
        return render(request, self.template, {"facebook_adset": facebook_adset,
                                               "source": source,
                                               "campaign": campaign,
                                               "content": content,
                                               "term": term,
                                               "lead_source": self.lead_source,
                                               "discount_code": "TELVI"
                                               })


class ElsaVNCOD(ElsaVN):
    template = 'vn/new_index_cod.html'
    lead_source = "Promo-BlackFri"


class ElsaEvent(View):
    def get(self, request):
        try:
            facebook_adset = request.GET.get('utm_medium')
            # logger.debug("facebook_adset/", type(facebook_adset), facebook_adset)
        except Exception as e:
            logger.debug("try getting utm_medium failed: ", e)
            facebook_adset = " "

        source = request.GET.get('utm_source')
        campaign = request.GET.get('utm_campaign')
        term = request.GET.get('utm_term')
        content = request.GET.get('utm_content')
        return render(request, 'vn/new_index_event.html', {"facebook_adset": facebook_adset,
                                                           "source": source,
                                                           "campaign": campaign,
                                                           "term": term,
                                                           "content": content,
                                                           "lead_source": "EVEIVY",
                                                           "discount_code": "EVEIVY"
                                                           })


class LearnWithAI(View):
    def get(self, request):
        try:
            facebook_adset = request.GET.get('utm_medium', '')
            # logger.debug("facebook_adset/", type(facebook_adset), facebook_adset)
        except Exception as e:
            logger.error("Error getting facebook_adset: %s" % e)
            facebook_adset = " "

        source = request.GET.get('utm_source', '')
        campaign = request.GET.get('utm_campaign', '')
        term = request.GET.get('utm_term')
        content = request.GET.get('utm_content')
        logger.info("User visit landing page Learn with AI from adset: {} - source: {} - campaign: {} - term: {} - content: {}".format(
            facebook_adset, source, campaign, term, content))

        return render(request, 'vn/learn_with_ai.html', {"facebook_adset": facebook_adset,
                                                         "source": source,
                                                         "campaign": campaign,
                                                         "term": term,
                                                         "content": content,
                                                         "lead_source": "LP08",
                                                         "discount_code": "TELVI"
                                                         })


class SpeakWithAI(View):
    def get(self, request):
        try:
            facebook_adset = request.GET.get('utm_medium', '')
        except Exception as e:
            logger.error("Error getting facebook_adset: %s" % e)
            facebook_adset = " "

        source = request.GET.get('utm_source', '')
        campaign = request.GET.get('utm_campaign', '')
        term = request.GET.get('utm_term')
        content = request.GET.get('utm_content')

        logger.info("User visit landing page Speak with AI from adset: {} - source: {} - campaign: {} - term: {} - content: {}".format(
            facebook_adset, source, campaign, term, content))

        return render(request, 'vn/speak_with_ai.html', {"facebook_adset": facebook_adset,
                                                         "source": source,
                                                         "campaign": campaign,
                                                         "term": term,
                                                         "content": content,
                                                         "lead_source": "LP10",
                                                         "discount_code": "TELVI"
                                                         })


class Adgo(View):
    def get(self, request):
        try:
            facebook_adset = request.GET.get('utm_medium')
            # logger.debug("facebook_adset/", type(facebook_adset), facebook_adset)
        except Exception as e:
            logger.debug("try getting utm_medium failed: ", e)
            facebook_adset = " "

        source = request.GET.get('utm_source')
        campaign = request.GET.get('utm_campaign')
        term = request.GET.get('utm_term')
        content = request.GET.get('utm_content')
        return render(request, 'vn/agency/adgo.html', {"facebook_adset": facebook_adset,
                                                       "source": source,
                                                       "campaign": campaign,
                                                       "term": term,
                                                       "content": content,
                                                       "lead_source": "OP",
                                                       "discount_code": "TELVI"
                                                       })


class OnlinePayment(View):
    def get(self, request):
        try:
            facebook_adset = request.GET.get('utm_medium')
        except Exception as e:
            logger.debug("try getting utm_medium failed: ", e)
            facebook_adset = " "

        source = request.GET.get('utm_source')
        campaign = request.GET.get('utm_campaign')
        term = request.GET.get('utm_term')
        content = request.GET.get('utm_content')
        return render(request, 'vn/online_payment.html', {"facebook_adset": facebook_adset,
                                                          "source": source,
                                                          "campaign": campaign,
                                                          "term": term,
                                                          "content": content,
                                                          "lead_source": "OP1",
                                                          "discount_code": "TELVI"
                                                          })


class ElsaVNTest(View):
    def get(self, request):
        try:
            facebook_adset = request.GET.get('utm_medium')
            # logger.debug("facebook_adset/", type(facebook_adset), facebook_adset)
        except Exception as e:
            logger.debug("try getting utm_medium failed: ", e)
            facebook_adset = " "

        source = request.GET.get('utm_source')
        campaign = request.GET.get('utm_campaign')
        term = request.GET.get('utm_term')
        content = request.GET.get('utm_content')
        return render(request, 'vn/new_index_test.html', {"facebook_adset": facebook_adset,
                                                          "source": source,
                                                          "campaign": campaign,
                                                          "term": term,
                                                          "content": content,
                                                          "lead_source": "LP1"
                                                          })
        # return render(request, 'vn/index.html', {
        # 'paypal_ID': '2PJCQ3AV6RLFA',
        # # 'membership': 'lifetime_membership'
        # })


class FamilyPromotion(View):
    def get(self, request):
        try:
            facebook_adset = request.GET.get('utm_medium', '')
            # logger.debug("facebook_adset/", type(facebook_adset), facebook_adset)
        except Exception as e:
            logger.debug("try getting utm_medium failed: ", e)
            facebook_adset = " "

        source = request.GET.get('utm_source', '')
        campaign = request.GET.get('utm_campaign', '')
        term = request.GET.get('utm_term')
        content = request.GET.get('utm_content')
        logger.info("User visit landing page LP5-Bame from adset: {} - source: {} - campaign: {} - term: {} - content: {}".format(
            facebook_adset, source, campaign, term, content))
        return render(request, 'vn/family_promotion.html', {"facebook_adset": facebook_adset,
                                                            "source": source,
                                                            "campaign": campaign,
                                                            "term": term,
                                                            "content": content,
                                                            "lead_source": "lp5-bame"
                                                            })


class ElsaVNOneYear(View):
    def get(self, request):
        try:
            facebook_adset = request.GET.get('utm_medium', '')
            # logger.debug("facebook_adset/", type(facebook_adset), facebook_adset)
        except Exception as e:
            logger.debug("try getting utm_medium failed: ", e)
            facebook_adset = " "

        source = request.GET.get('utm_source', '')
        campaign = request.GET.get('utm_campaign', '')
        term = request.GET.get('utm_term')
        content = request.GET.get('utm_content')
        logger.info("User visit landing page vn-1-year from adset: {} - source: {} - campaign: {} - term: {} - content: {}".format(
            facebook_adset, source, campaign, term, content))

        return render(request, 'vn/new_index_split_price.html', {"facebook_adset": facebook_adset,
                                                                 "source": source,
                                                                 "campaign": campaign,
                                                                 "term": term,
                                                                 "content": content,
                                                                 "lead_source": "LP4-1-year",
                                                                 "is_one_year": True,
                                                                 "discount_code": "TELVI"
                                                                 })


class ElsaVNLifetime(View):
    def get(self, request):
        try:
            facebook_adset = request.GET.get('utm_medium')
            # logger.debug("facebook_adset/", type(facebook_adset), facebook_adset)
        except Exception as e:
            logger.debug("try getting utm_medium failed: ", e)
            facebook_adset = " "

        source = request.GET.get('utm_source')
        campaign = request.GET.get('utm_campaign')
        term = request.GET.get('utm_term')
        content = request.GET.get('utm_content')
        return render(request, 'vn/new_index_split_price.html', {"facebook_adset": facebook_adset,
                                                                 "source": source,
                                                                 "campaign": campaign,
                                                                 "term": term,
                                                                 "content": content,
                                                                 "lead_source": "LP3-lifetime",
                                                                 "is_one_year": False,
                                                                 })

# inactive campaigns

# class DiscountWeek(View):
# 	def get(self, request):
# 		return render(request, 'pages/discountweek.html')

# class Student(View):
# 	def get(self, request):
# 		return render(request, 'pages/payment.html')

# class Discount(View):
# 	def get(self, request):
# 		return render(request, 'pages/discount.html')

# class LifetimeDiscount(View):
# 	def get(self, request):
# 		return render(request, 'pages/lifetimediscount.html')

# class SamsungVN(View):
# 	def get(self, request):
# 		return render(request, 'pages/samsungVN.html')

# class EllieTrangNgo(View):
# 	def get(self, request):
# 		return render(request, 'pages/EllieTrangNgo.html')


class About(View):
    def get(self, request):
        return render(request, 'pages/v2/about.html')


class Contact(View):
    def get(self, request):
        set_vi_language(request)
        if (request.LANGUAGE_CODE == 'vi') and 'vi' in request.path:
            return render(request, 'pages/v2/contact.html')

        return render(request, 'pages/v2/contact.html')

    def post(self, request):
        to_email = 'support@elsanow.io'
        from_email = request.POST.get('email')
        name = request.POST.get('name')

        subject = 'Contact form submission from ' + name

        text_content = request.POST.get('message')

        send_mail(
            subject,
            text_content,
            from_email,
            [to_email, 'vien@elsanow.io'],
            fail_silently=False,
        )

        return render(request, 'pages/v2/contact.html', {'msg': 'Sent!'
                                                         })


class ContactVN(View):
    def get(self, request):
        return render(request, 'pages/contact-vn.html')


class GoogleVerify(View):
    def get(self, request):
        return render(request, 'pages/googlec54ae7914c848522.html')

# END STATIC PAGES


class Dashboard(View):
    def get(self, request):
        return render(request, 'pages/user-dash.html', {'GOOGLE_RECAPTCHA_SECRET_KEY': settings.GOOGLE_RECAPTCHA_SITE_KEY})

    def post(self, request):
        # Form Params
        email = request.POST.get('email')
        password = request.POST.get('password')
        request_type = request.POST.get('type')
        facebook_token = request.POST.get('facebook_token')
        server = request.POST.get('server')
        logger.debug("server: ", server)
        # get google captcha
        CAPTCHA_URL = settings.CAPTCHA_URL
        values = {
            'secret': settings.GOOGLE_RECAPTCHA_SECRET_KEY,
            'response': request.POST.get(u'g-recaptcha-response', None),
            'remoteip': request.META.get("REMOTE_ADDR", None),
        }
        captcha_response = requests.post(CAPTCHA_URL, params=values)
        result = json.loads(captcha_response.text)['success']

        # change urls and tokens if there's a server params in url
        if server == 'staging':
            LOGIN_URL = settings.STAGING_LOGIN_URL
            DOWNLOAD_DATA_URL = settings.STAGING_DOWNLOAD_DATA_URL
            TOKEN = settings.DEVELOPMENT_TOKEN
            DELETE_URL = settings.STAGING_DELETE_URL
        else:
            LOGIN_URL = settings.LOGIN_URL
            DOWNLOAD_DATA_URL = settings.DOWNLOAD_DATA_URL
            TOKEN = settings.PRODUCTION_TOKEN
            DELETE_URL = settings.DELETE_URL

        headers = {"x-access-token": TOKEN}
        # Check if it is a fb login
        if request_type == 'fb_login':
            body = {"facebook_token": facebook_token}
            response = requests.post(LOGIN_URL, headers=headers, json=body)
            if response.status_code == 200:
                session_token = json.loads(response.text)['session']
                return render(request, 'pages/dashboard.html', {"session_token": session_token, "email": 'facebook', "facebook_token": facebook_token, "server": server})
            else:
                error = 'Invalid email/password'
                return render(request, 'pages/user-dash.html', {'error': error})

        # handle download data request
        elif request_type == 'downloadData':
            session_token = request.POST.get('session-token')
            download_data_headers = {"x-access-token": TOKEN,  "x-session-token": session_token}
            response = requests.get(DOWNLOAD_DATA_URL + email, headers=download_data_headers)

            if response.status_code == 202:
                return render(request, 'pages/dashboard.html', {"success_msg": "A link to download your data has been sent to your email.", "display": "none"})
            else:
                return render(request, 'pages/user-dash.html', {"error": "An error has occured. Please log in and try again."})

        # handle delete request form. This elif allows using post as a faux delete request
        elif request_type == 'delete':
            session_token = request.POST.get('session-token')
            facebook_token = request.POST.get('facebook_token')
            # password = request.POST.get('password')
            # email = request.POST.get('email')
            # print ('delete email', email)
            delete_headers = {"x-access-token": TOKEN, "x-session-token": session_token}
            logger.debug("delete_headers", delete_headers)
            if(email == 'facebook'):
                body = {"type": "facebook", "facebook_token": facebook_token}
            else:
                body = {"email": email, "password": password}
            logger.debug("Delete Body: ", body)
            response = requests.delete(DELETE_URL, headers=delete_headers, json=body)
            logger.debug("Response from delete: ", response.text, response.status_code)
            success_msg = "Your account was successfully deleted. If you changed your mind, please sign up again."
            if(response.status_code == 200):
                return render(request, 'pages/login.html', {"error": success_msg})
            else:
                return render(request, 'pages/user-dash.html', {"error": "Your account was not deleted. Please try again."})

        # regular email and password flow
        else:
            # Make call to user server
            body = {"email": email, "password": password}
            response = requests.post(LOGIN_URL, headers=headers, json=body)
            if response.status_code == 200:
                session_token = json.loads(response.text)['session']
                # check if captcha is valid
                if result:
                    return render(request, 'pages/dashboard.html', {"session_token": session_token, "email": email, "password": password, "server": server})
                else:
                    return render(request, 'pages/user-dash.html', {"error": "Only humans allowed!", "server": server})
            else:
                return render(request, 'pages/user-dash.html', {"error": "Invalid email/password.", "server": server})


class LoginView(View):

    def get(self, request):
        country = get_ip(request)
        print('-=--get_ip', country)
        template_login = 'pages/login_vn.html' if country == 'VN' else 'pages/login.html'
        return render(request, template_login, {'GOOGLE_RECAPTCHA_SITE_KEY': settings.GOOGLE_RECAPTCHA_SITE_KEY})

    def post(self, request):
        # Form Params
        email = request.POST.get('email')
        password = request.POST.get('password')
        voucher = request.POST.get('voucher')
        request_type = request.POST.get('type')
        server = request.POST.get('server')
        facebook_token = request.POST.get('facebook_token')
        country = get_ip(request)
        template_login = 'pages/login_vn.html' if country == 'VN' else 'pages/login.html'
        template_redeem = 'pages/redeem_vn.html' if country == 'VN' else 'pages/redeem.html'

        user_ip = ""
        # logger.debug("x_forwarded_for", x_forwarded_for)
        try:
            x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
            if x_forwarded_for:
                user_ip = x_forwarded_for.split(',')[0]
            else:
                user_ip = request.META.get('REMOTE_ADDR')
            # logger.debug("ip: ", user_ip)
        except Exception as e:
            logger.debug("get forwarded ip failed: ", e)

        # change urls and tokens there's a server params in url
        if server == 'staging':
            LOGIN_URL = settings.STAGING_LOGIN_URL
            BASE_VOUCHER_URL = settings.STAGING_VOUCHER_URL
            TOKEN = settings.DEVELOPMENT_TOKEN
        else:
            LOGIN_URL = settings.LOGIN_URL
            BASE_VOUCHER_URL = settings.VOUCHER_URL
            TOKEN = settings.PRODUCTION_TOKEN
        headers = {"x-access-token": TOKEN, "X-Forwarded-For": user_ip}

        # Check if it is a fb login
        if request_type == 'fb_login':
            body = {"facebook_token": facebook_token}
            response = requests.post(LOGIN_URL, headers=headers, json=body)
            if response.status_code == 200:
                session_token = json.loads(response.text)['session']
                # check if voucher exists in hidden field
                if voucher != "":
                    logger.debug("voucher is not null", voucher)
                    voucher_headers = {"x-access-token": TOKEN, "x-session-token": session_token}
                    VOUCHER_URL = BASE_VOUCHER_URL + voucher
                    # activate voucher with voucher in url
                    try:
                        response = requests.post(VOUCHER_URL, headers=voucher_headers)
                    except Exception as e:
                        error = 'Kích hoạt voucher xảy ra lỗi' if country == 'VN' else 'Redeem voucher fail'
                        logger.error('The exception when call API active voucher {}'.format(e))
                        return render(request, template_redeem, {'error': error, 'session_token': session_token})

                    return render(request, 'pages/results.html')
                # render redeem form after login
                return render(request, template_redeem, {"session_token": session_token, "server": server})
            else:
                if country == 'VN':
                    error = 'Không đúng email/mật khẩu đăng nhập'
                else:
                    error = 'Invalid email/password'
                return render(request, template_login, {'error': error})

        else:
            body = {"email": email, "password": password}
            try:
                response = requests.post(LOGIN_URL, headers=headers, json=body)
            except Exception as e:
                logger.error('The exception when call API authentication {}'.format(e))
                _msg = ''
                if country == 'VN':
                    _msg = 'Không đúng email hoặc mật khẩu đăng nhập'
                else:
                    _msg = 'Invalid email/password'
                return render(request, template_login, {'error': _msg})
            # Make call to user server
            if response.status_code == 200:
                session_token = json.loads(response.text)['session']
                logger.debug("session_token: ", session_token)
                # check if voucher exists in hidden field
                if voucher != "":
                    logger.debug("voucher is not null", voucher)
                    voucher_headers = {"x-access-token": TOKEN, "x-session-token": session_token}
                    VOUCHER_URL = BASE_VOUCHER_URL + voucher
                    # activate voucher with voucher in url
                    try:
                        response = requests.post(VOUCHER_URL, headers=voucher_headers)
                    except Exception as e:
                        logger.error('The exception when call API active voucher {}'.format(e))
                        _msg = 'Không đúng email hoặc mật khẩu đăng nhập' if country == 'VN' else 'Invalid email/password'
                        return render(request, template_login, {'error': _msg})

                    return render(request, 'pages/results.html')
                # render redeem form after login
                return render(request, template_redeem, {"session_token": session_token, "server": server})

            else:
                logger.debug("error", response.status_code, response.text, body)
                if country == 'VN':
                    error = 'Không đúng email hoặc mật khẩu đăng nhập'
                else:
                    error = 'Invalid email/password'
                return render(request, template_login, {'error': error})


class RedeemVoucherView(View):

    def get(self, request):
        country = get_ip(request)
        if country == 'VN':
            return render(request, 'pages/login_vn.html')
        return render(request, 'pages/login.html')

    def post(self, request):

        logger.debug("Form params: %s", request.body)
        # Params to post to user server
        session_token = request.POST.get('session_token')
        server = request.POST.get('server')
        voucher = request.POST.get('voucher')
        user_ip = ""
        country = get_ip(request)
        context = {}
        template_redeem = 'pages/redeem_vn.html' if country == 'VN' else 'pages/redeem.html'
        # logger.debug("x_forwarded_for", x_forwarded_for)
        try:
            x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
            if x_forwarded_for:
                user_ip = x_forwarded_for.split(',')[0]
            else:
                user_ip = request.META.get('REMOTE_ADDR')
        except Exception as e:
            logger.debug("get forwarded ip failed: ", e)
        # Change token and url if server is staging
        if server == 'staging':
            TOKEN = settings.DEVELOPMENT_TOKEN
            VOUCHER_BASE_URL = settings.STAGING_VOUCHER_URL
        else:
            TOKEN = settings.PRODUCTION_TOKEN
            VOUCHER_BASE_URL = settings.VOUCHER_URL
        headers = {"x-access-token": TOKEN,
                   "x-session-token": session_token, "X-Forwarded-For": user_ip}
        VOUCHER_URL = VOUCHER_BASE_URL + voucher
        # logger.debug("***********", headers)
        # Make call to user server
        response = requests.post(VOUCHER_URL, headers=headers)
        logger.debug(response.status_code, response.text)
        if 200 <= response.status_code < 300:
            # if response.status_code == 202:
            return render(request, 'pages/results.html')
        # check if user already adds voucher to account
        elif response.status_code == 400:
            error = json.loads(response.text)['message']
            # customize message
            if 'depleted' in error:
                # error = 'Mã khoá học {} đã được kích hoạt và không thể sử dụng lại'.format(voucher) if country == 'VN' else "Voucher {} has been redeemed and cannot be used again".format(voucher)
                error = 'Mã kích hoạt {} không chính xác hoặc đã hết hạn'.format(
                    voucher) if country == 'VN' else "Invalid Code or expired {}".format(voucher)
            elif 'already' in error:
                if country == 'VN':
                    error = "Mã kích hoạt {} đã được sử dụng. Nếu bạn cần hỗ trợ, xin vui lòng liên hệ với, xin vui lòng liên hệ với support@elsanow.io".format(
                        voucher)
                else:
                    error = "Voucher {} has been redeemed. If you need support, please contact support@elsanow.io".format(
                        voucher)

            return render(request, template_redeem, {'error': error, 'session_token': session_token})

        else:
            if country == 'VN':
                context = {'error': "Mã kích hoạt không chính xác", 'session_token': session_token}
            else:
                context = {'error': "Invalid Code", 'session_token': session_token}
            return render(request, template_redeem, context)


class SignUp(View):

    def post(self, request):
        # form params
        username = request.POST.get('username')
        email = request.POST.get('email')
        password = request.POST.get('password')
        finish_onboard = request.POST.get('finish_onboard').lower() == 'true'
        facebook_token = request.POST.get('facebook_token')
        request_type = request.POST.get('type')
        server = request.POST.get('server')
        user_ip = ""
        country = get_ip(request)
        template_login = 'pages/login_vn.html' if country == 'VN' else 'pages/login.html'
        template_redeem = 'pages/redeem_vn.html' if country == 'VN' else 'pages/redeem.html'
        # logger.debug("x_forwarded_for", x_forwarded_for)
        try:
            x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
            if x_forwarded_for:
                user_ip = x_forwarded_for.split(',')[0]
            else:
                user_ip = request.META.get('REMOTE_ADDR')
            # logger.debug("ip: ", user_ip)
        except Exception as e:
            logger.debug("get forwarded ip failed: ", e)
        # change urls and tokens there's a server params in url
        if server == 'staging':
            SIGNUP_URL = settings.STAGING_SIGNUP_URL
            TOKEN = settings.DEVELOPMENT_TOKEN
        else:
            SIGNUP_URL = settings.SIGNUP_URL
            TOKEN = settings.PRODUCTION_TOKEN
        headers = {"x-access-token": TOKEN, "X-Forwarded-For": user_ip}
        logger.debug("headers: ", headers)
        # check if it is a fb signup
        if request_type == "fb_signup":
            body = {"facebook_token": facebook_token, "finish_onboard": finish_onboard}
        else:
            body = {"email": email, "password": password,
                    "finish_onboard": finish_onboard, "username": username}
        # make call to user server
        try:
            response = requests.post(SIGNUP_URL, headers=headers, json=body)
        except Exception as e:
            _error = 'Đăng ký thất bại' if country == 'VN' else 'Sign up fail'
            return render(request, template_login, {"error": _error})

        if response.status_code == 201:
            # sign users in after they have successfully signed up
            logger.info("login requests body: {}".format(body))
            try:
                login_response = requests.post(settings.LOGIN_URL, headers=headers, json=body)
            except Exception as e:
                _error = 'Đăng nhập thất bại' if country == 'VN' else 'Login fail'
                return render(request, template_login, {"error": _error})

            logger.debug("login requests: ", login_response.text, login_response.status_code)
            # get session token to pass to voucher
            session_token = json.loads(login_response.text)['session']
            context = {}
            if country == 'VN':
                context = {"welcome_message": "Chào mừng đã đến với Elsa!",
                           "server": server, "session_token": session_token}
            else:
                context = {"welcome_message": "Welcome to Elsa!",
                           "server": server, "session_token": session_token}
            return render(request, template_redeem, context)
        elif response.status_code == 409:
            _error = 'Tài khoản email đã được sử dụng trước đây, vui lòng đăng nhập' if country == 'VN' else 'Email already exists. Please sign in.'
            return render(request, template_login, {"error": _error})

        else:
            _error = 'Vui lòng thử lại mà không có ký tự đặc biệt trong mật khẩu của bạn' if country == 'VN' else 'Please try again without special characters in your password'
            return render(request, template_login, {"error": _error})


def resetPassword(request):
    if request.method == 'GET':
        return redirect('login')

    if request.method == 'POST':
        email = request.POST.get('email')
        server = request.POST.get('pw-server')
        country = get_ip(request)
        template_login = 'pages/login_vn.html' if country == 'VN' else 'pages/login.html'
        if server == "staging":
            PASSWORD_RESET_URL = settings.STAGING_PASSWORD_RESET_URL + email
            TOKEN = settings.DEVELOPMENT_TOKEN
        else:
            PASSWORD_RESET_URL = settings.PASSWORD_RESET_URL + email
            TOKEN = settings.PRODUCTION_TOKEN
        headers = {"x-access-token": TOKEN}
        response = requests.get(PASSWORD_RESET_URL, headers=headers)
        logger.debug(response.status_code, response.text)
        # message = json.loads(response.text)['message'] + ""
        message = "Một liên kết đã được gửi tới {} để thay đổi mật khẩu của bạn. Vui lòng kiểm tra email của bạn và thư mục Spam".format(
            email) if country == 'VN' else "A link was sent to {} to change your password. Please check your email and the Spam folder.".format(email)
        if response.status_code == 200:
            return render(request, template_login, {"error": message})
        else:
            error = 'Địa chỉ email không chính xác' if country == 'VN' else 'Invalid Email Address'
            return render(request, template_login, {"error": error})


class ResetPassView(View):
    def get(self, request):
        hash = request.GET.get('h')
        if not hash:
            return redirect('login')
        return render(request, 'pages/reset-password.html', {"hash": hash})

    def post(self, request):
        hash = request.GET.get('h')
        server = request.GET.get('server')
        password = request.POST.get('password')

        LOGIN_URL = settings.PRODUCTION_URL + "/api/v1/password/reset"
        if server == 'staging':
            LOGIN_URL = settings.STAGING_URL + "/user/api/v1/password/reset"

        TOKEN = settings.PRODUCTION_TOKEN
        headers = {"x-access-token": TOKEN}
        data = {
            "hash": hash,
            "password": password
        }
        response = requests.post(LOGIN_URL, headers=headers, json=data)
        return HttpResponse(json.dumps({'status': response.status_code}), content_type='application/json', status=response.status_code)


class TestAppSpecial(View):
    def get(self, request):
        country = get_ip(request)
        device = ""
        try:
            user_agent = request.META.get('HTTP_USER_AGENT', '').lower()
            if "iphone" in user_agent.lower():
                device = "iPhone"
            else:
                device = "!iPhone"
        except:
            logger.debug("error geting user agent")
        if (country == 'VN') or request.LANGUAGE_CODE == 'vi':
            page_template = 'promo_campaigns/new_holiday_vn_template.html'
        elif(country == 'JP') or request.LANGUAGE_CODE == 'ja':
            page_template = 'promo_campaigns/special_jp_template.html'
        else:
            page_template = 'promo_campaigns/new_holiday_template.html'

        return render(request, page_template, {
            'pixel_id': "1932551870109661",
            'deal_name': "Test App Special",
            'discount_code': "Test APPSPECIAL",
            'paypal_code': "EVGR8AZ6ELX2U",
            'special_bogo_display': 'none !important;',
            'facebook_ids': facebook_ids(),
            'country': country,
            'device': device
        })


class Test(View):
    def set_cookie(self, request, response):
        print(dict(request.GET))
        value = self.get_cookie(request)
        response.set_cookie('visits', value + 1)
        return response

    def get_cookie(self, request):
        if request.COOKIES.get('visits'):
            value = int(request.COOKIES.get('visits'))
            return value
        return 0

    def hung_test(self, request):
        response = render(request, 'test.html', {'visits': self.get_cookie(request) + 1})
        return self.set_cookie(request, response)

    def get(self, request):
        # return self.vien_test(request)
        return self.hung_test(request)

    def vien_test(self, request):
        # token = Payment.get_zoho_token()
        DIRNAME = os.path.dirname(__file__)
        scope = ['https://spreadsheets.google.com/feeds', 'https://www.googleapis.com/auth/drive']
        creds = ServiceAccountCredentials.from_json_keyfile_name(
            os.path.join(DIRNAME, 'client_secret.json'), scope)
        client = gspread.authorize(creds)
        # rev_tracking_sheet = client.open_by_key('1j0hSvPRHqLvdb76iyFigcCEMQGHyS_tK4GsCRoAN0Gw').get_worksheet(0)

        sheet = client.open_by_key('1wQ3S4MU0kQ_vNEYd451f6nPCUd4Y18KrVUjuBzjwBZQ').sheet1
        # month = sheet.cell(2, 6, value_render_option='FORMULA').value
        # for voucher in voucher_list:
        now = datetime.datetime.now()
        formatted_date = now.strftime("%Y-%m-%d")
        month = now.strftime("%m")
        # row = [membership, code, formatted_date, price, discount, month]
        row = ["testcodelifetime", "CLEVRSUN", formatted_date, "79.99", "20%", month, "PayPal"]
        sheet.insert_row(row, index=2, value_input_option="USER_ENTERED")
        # month = rev_tracking_sheet.cell(2, 5, value_render_option='FORMULA').value
        # gross_revenue = rev_tracking_sheet.cell(2, 9, value_render_option='FORMULA').value
        # row_2019 = ["lifetime_membership", "test_voucher_code_2", "vien@elsanow.io", formatted_date, month, "20%", "IELTS9", "79.99", gross_revenue]
        # rev_tracking_sheet.insert_row(row_2019, index=2, value_input_option="USER_ENTERED")
        # logger.debug("token: ", token)
        return HttpResponse("Vien is awesome")
        # country = get_ip(request)
        # if(country == 'VN'):
        # 	page_template = 'promo_campaigns/new_holiday_vn_template.html'
        # 	paypal_code = "V47VX83XVKDWN"
        # 	elif(country == 'JP'):
        # 		page_template = 'promo_campaigns/new_holiday_template.html'
        # else:
        # 	page_template = 'promo_campaigns/new_holiday_template.html'
        # return render(request, page_template, {
        # 	'deal_name': "Holiday Special",
        # 	'discount_code': "HolidaySpecialEN",
        # 	'paypal_code': "",
        # 	# 'paypal_code': "",
        # 	'facebook_ids': facebook_ids()
        # 	})
        # self.post_to_gsheet()
        # DIRNAME = os.path.dirname(__file__)
        # scope = ['https://spreadsheets.google.com/feeds','https://www.googleapis.com/auth/drive']
        # creds = ServiceAccountCredentials.from_json_keyfile_name(os.path.join(DIRNAME, 'client_secret.json'), scope)
        # client = gspread.authorize(creds)
        # #
        # rev_tracking_sheet = client.open_by_key('1ERYM7LsO5MvswOyThNQYtVcTxUXThWXOcQU19AIblaM').get_worksheet(0)
        # # worksheet_list = rev_tracking_sheet.worksheets()
        # # logger.debug("sheets: ", worksheet_list)
        # logger.debug("rev_tracking_sheet: ", rev_tracking_sheet)
        # #
        # month = rev_tracking_sheet.cell(2, 6, value_render_option='FORMULA').value
        # logger.debug("month: ", month)
        # # #
        # row = ["lifetime_memerbship", "testingcode", "vien@elsanow.io", "11/05/2018", "", month, "PayPal", "80%", "", "influencer", "internal campaign", 59.99]
        # rev_tracking_sheet.insert_row(row, index=2, value_input_option="USER_ENTERED")
        # # logger.debug("tracked", rev_tracking_sheet.insert_row(row, index=2, value_input_option="USER_ENTERED"))
        #
        # # logger.debug("sheet cell 2", rev_tracking_sheet.row(1))
        #
        # return render(request, 'promo_campaigns/special_jp_template.html')

    def post_to_gsheet(self):
        DIRNAME = os.path.dirname(__file__)
        scope = ['https://spreadsheets.google.com/feeds', 'https://www.googleapis.com/auth/drive']
        creds = ServiceAccountCredentials.from_json_keyfile_name(
            os.path.join(DIRNAME, 'client_secret.json'), scope)
        client = gspread.authorize(creds)
        # now = datetime.datetime.now()
        # formatted_date = now.strftime("%Y-%m-%d %H:%M")

        sheet = client.open_by_key('1b20UK8Az-8HrDvT1TXeozHLd-LlBjAAQnKtJZhJyDME').sheet1
        month = sheet.cell(2, 5, value_render_option='FORMULA').value
        discount = sheet.cell(2, 6, value_render_option='FORMULA').value
        usd = sheet.cell(2, 7, value_render_option='FORMULA').value
        note = ""
        rev_share = sheet.cell(2, 9, value_render_option='FORMULA').value

        row = ["lifetime_membership", "kinyuunikkiiNWYUI7", "nodachihiro@gmail.com",
               "2018-08-06 16:58", month, discount, usd, note, rev_share]
        # logger.debug("cell value", sheet.cell(2, 5, value_render_option='FORMULA').value)
        # logger.debug("type cell value", type(sheet.cell(2, 5, value_render_option='FORMULA').value))
        # logger.debug("sheet", sheet)
        sheet.insert_row(row, index=2, value_input_option="USER_ENTERED")


class MarkdownView(TemplateView):
    template_name = "markdown.html"
    markdown = None

    def get_context_data(self, **kwargs):
        context = super(MarkdownView, self).get_context_data(**kwargs)
        context["markdown"] = self.markdown
        return context


class PrivacyViView(MarkdownView):
    markdown = markdown_template("privacy_vi.md")


class PrivacyView(MarkdownView):
    markdown = markdown_template("privacy.md")


class TermsView(MarkdownView):
    markdown = markdown_template("terms.md")


class TermsViView(MarkdownView):
    markdown = markdown_template("terms_vi.md")


class Homev2(View):
    def get(self, request):
        set_vi_language(request)
        return render(request, 'pages/v2/index.html')


class HomeRedirect(View):
    def get(self, request):
        set_vi_language(request)
        if request.LANGUAGE_CODE == 'vi':
            return redirect('/vi')
        if request.LANGUAGE_CODE == 'en':
            return redirect('/en')
        if request.LANGUAGE_CODE == 'ja':
            return redirect('/ja')


class Homev2JA(View):
    def get(self, request):
        return render(request, 'pages/v2/index.html', {"JA": "translate"})

class Page404View(View):
    def get(self, request):
        set_vi_language(request)
        return render(request, 'pages/v2/404.html')


class Products(View):
    def get(self, request):
        set_vi_language(request)
        return render(request, 'pages/v2/product.html')


class SuccessStories(View):
    def get(self, request):
        return HttpResponseNotFound(status=404)


class AboutUs(View):
    def get(self, request):
        return HttpResponseNotFound(status=404)


class InviteFriend(View):
    def get(self, request):
        set_vi_language(request)
        return render(request, 'pages/invite-friend.html')


class RefundGuide(MarkdownView):
    markdown = markdown_template("refund.md")


class Faqs(View):
    def get(self, request):
        set_vi_language(request)
        if(request.LANGUAGE_CODE == 'vi'):
            template = 'pages/v2/faq_vi.html'
        elif(request.LANGUAGE_CODE == 'ja'):
            template = 'pages/v2/faq_ja.html'
        else:
            template = 'pages/v2/faq.html'
        return render(request, template)


class Aboutv2(View):
    def get(self, request):
        set_vi_language(request)
        return render(request, 'pages/v2/about.html')


class Contactv2(View):
    def get(self, request):
        set_vi_language(request)
        return render(request, 'pages/v2/contact.html')


class Careersv2(View):
    def get(self, request):
        set_vi_language(request)
        request.session['link'] = "TEST"
        return render(request, 'pages/v2/careers.html')


class Careersv3(View):
    def get(self, request):
        set_vi_language(request)
        return render(request, 'pages/v3/careers.html')


class Home(View):
    def get(self, request):
        set_vi_language(request)
        return render(request, 'pages/v2/index.html')


class Logit(View):
    def post(self, request):
        message = request.POST.get('message', '')
        level = request.POST.get('level', 'info')
        if level == "critical":
            logger.critical(message)
        elif level == "error":
            logger.error(message)
        elif level == "warn":
            logger.warn(message)
        elif level == "info":
            logger.info(message)
        elif level == "debug":
            logger.debug(message)
        else:
            logger.debug("No valid combination passed in")
        return HttpResponse(json.dumps({'message': message}), content_type='application/json')


class ThayGiaoThuan(View):
    def get(self, request):
        try:
            facebook_adset = request.GET.get('utm_medium', '')
        # logger.debug("facebook_adset/", type(facebook_adset), facebook_adset)
        except Exception as e:
            logger.debug("try getting utm_medium failed: ", e)
            facebook_adset = " "

        source = request.GET.get('utm_source', '')
        campaign = request.GET.get('utm_campaign', '')
        logger.info(
            "User visit affiliate page thaygiaothuan from adset: {} - source: {} - campaign: {}".format(facebook_adset, source,
                                                                                                        campaign))
        return render(request, 'vn/new_index.html', {"facebook_adset": facebook_adset,
                                                     "source": source,
                                                     "campaign": campaign,
                                                     "lead_source": "thaygiaothuan",
                                                     "discount_code": "TELVI"
                                                     })


class LandingPageB2BView(View):
    def get(self, request):
        set_vi_language(request)
        title = ''
        if (request.LANGUAGE_CODE == 'vi'):
            title = "ELSA 3-trong-1 - Giải pháp đào tạo tiếng Anh cho doanh nghiệp"
        else:
            title = "ELSA 3-in-1 - English learning solution for your business"
        return render(request, 'pages/b2b/index.html', {
            "title": title
        })


class ElsaInstantView(View):
    def get(self, request):
        return render(request, 'pages/elsa-instant/index.html')


class WordEventView(View):
    def get(self, request):
        return render(request, 'pages/word-event/index.html')
