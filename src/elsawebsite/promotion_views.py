###################### DISCOUNT CAMPAIGNS ######################################
import base64

from django.conf import settings
from django.shortcuts import render
from django.utils import translation
from django.views import View

from api.models import Referral
from elsawebsite.discount_plan import ORDER_DESCRIPTION
from elsawebsite.utils import email
from helper import profile as pf
from .utils import *
from .landing_views import BaseLandingView

logger = logging.getLogger(__name__)


class Mutsuo(View):
    def get(self, request):
        return render(request, 'promo_campaigns/special_jp_template.html', {
            'deal_name': "E-E-LEARNING",
            'discount_code': "EELEARNING",
            'paypal_code': "2TUDGGLRH44YE",
            'special_bogo_display': 'none !important;',
            'facebook_ids': facebook_ids(),
            'elsa_info': ELSA_INFO,
            'environ': settings.ENVIRON,
        })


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
        elif (country == 'JP') or request.LANGUAGE_CODE == 'ja':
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
            'device': device,
            'elsa_info': ELSA_INFO,
            'environ': settings.ENVIRON,
        })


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
            'device': 'iPhone',
            'elsa_info': ELSA_INFO,
            'environ': settings.ENVIRON,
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
            'device': 'iPhone',
            'elsa_info': ELSA_INFO,
            'environ': settings.ENVIRON,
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
            'device': device,
            'elsa_info': ELSA_INFO,
            'environ': settings.ENVIRON,
        })


class SeacYournextu(SeacTH):
    page_template = 'promo_campaigns/seac_yournextu_template.html'
    paypal_code = 'SC7NU47SY597E'
    title = 'ELSA-SEACThailand-Yournextu'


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
            'facebook_ids': facebook_ids(),
            'elsa_info': ELSA_INFO,
            'environ': settings.ENVIRON,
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
            'facebook_ids': facebook_ids(),
            'elsa_info': ELSA_INFO,
            'environ': settings.ENVIRON,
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
            'facebook_ids': facebook_ids(),
            'elsa_info': ELSA_INFO,
            'environ': settings.ENVIRON,
        })


class Promembership(View):
    def get(self, request):
        language = translation.get_language()
        if language == 'vi':
            country = 'VN'
        elif language == 'ja':
            country = 'JA'
        elif language == 'en':
            country = 'US'
        else:
            country = get_ip(request)
        if country == 'VN':
            page_template = 'promo_campaigns/promembership_vn_template.html'
            paypal_code = "VF6DFYDBH2M8Q"
        elif country == 'JA':
            page_template = 'promo_campaigns/special_jp_template.html'
            paypal_code = "8RMNU457L6Q8G"
        elif country == 'IN':
            page_template = 'promo_campaigns/new_holiday_template.html'
            paypal_code = "285VUTEEEC7HY"
        elif country == "TH":
            page_template = 'promo_campaigns/new_holiday_template.html'
            paypal_code = "TPE9YY5TLN9WA"
        else:
            if country == 'US':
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
            'device': 'iPhone',
            'elsa_info': ELSA_INFO,
            'environ': settings.ENVIRON,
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
            'elsa_info': ELSA_INFO,
            'environ': settings.ENVIRON,
        })


class CEOSpecialEN(View):
    def get(self, request):
        country = get_ip(request)
        online_code = ""
        if (country == 'VN'):
            page_template = 'promo_campaigns/new_holiday_vn_template.html'
            paypal_code = "LEQW3MNX89J2U"
            online_code = "EMAVICE"
        elif (country == 'JP'):
            page_template = 'promo_campaigns/special_jp_template.html'
            paypal_code = "U3HPCSTJGDDPS"
        else:
            if (country == 'US'):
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
            'country': country,
            'elsa_info': ELSA_INFO,
            'lead_source': 'ceospecial',
            'environ': settings.ENVIRON,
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
            'facebook_ids': facebook_ids(),
            'elsa_info': ELSA_INFO,
            'environ': settings.ENVIRON,
        })


class Day7SpecialEN(View):
    def get(self, request):
        country = get_ip(request)
        online_code = ""
        if (country == 'VN') or request.LANGUAGE_CODE == 'vi':
            page_template = 'promo_campaigns/new_holiday_vn_template.html'
            paypal_code = "TB9CU9JZNR3PN"
            online_code = "EMAVID7"
        elif (country == 'JP') or request.LANGUAGE_CODE == 'ja':
            page_template = 'promo_campaigns/special_jp_template.html'
            paypal_code = "V69SW9JZ92ZBC"
        elif (country == 'IN'):
            page_template = 'promo_campaigns/new_holiday_template.html'
            paypal_code = "2NW9RUD95XQVC"
        else:
            if (country == 'US'):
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
            'country': country,
            'elsa_info': ELSA_INFO,
            'lead_source': 'day7special',
            'environ': settings.ENVIRON,
        })


class Day7SpecialVN(View):
    def get(self, request):
        page_template = 'promo_campaigns/new_holiday_vn_template.html'
        return render(request, page_template, {
            'pixel_id': "1932551870109661",
            'deal_name': "Day 7",
            'discount_code': "DAY7VN",
            'paypal_code': "V47VX83XVKDWN",
            'facebook_ids': facebook_ids(),
            'elsa_info': ELSA_INFO,
            'environ': settings.ENVIRON,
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
            'country': "US",
            'elsa_info': ELSA_INFO,
            'environ': settings.ENVIRON,
        })


class EmailSpecialEN(BaseLandingView):
    def get(self, request):
        country = get_ip(request)
        online_code = ""
        hide_lifetime_membership = hide_lifetime(country)
        if (country == 'VN') or request.LANGUAGE_CODE == 'vi':
            set_lang(request, 'vi')
            request.LANGUAGE_CODE = 'vi'
            # page_template = 'promo_campaigns/new_holiday_vn_template.html'
            paypal_code = "V47VX83XVKDWN"
            online_code = "EMAVIEM"
            discount_code = online_code
            self.prefix = discount_code
            page_template = 'promo_campaigns/elsa-pro.html'
        elif (country == 'JP') or request.LANGUAGE_CODE == 'ja':
            page_template = 'promo_campaigns/special_jp_template.html'
            paypal_code = "U3HPCSTJGDDPS"
            discount_code = "EMAILSPECIALJP"
        elif (country == 'IN'):
            page_template = 'promo_campaigns/new_holiday_template.html'
            paypal_code = "RL83BSD4VJQZU"
            discount_code = "EMAILSPECIALIN"
        else:
            if (country == 'US'):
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
            'country': country,
            'elsa_info': ELSA_INFO,
            'lead_source': 'EmailSpecial',
            'hide_lifetime': hide_lifetime_membership,
            'order_description': ORDER_DESCRIPTION.get(request.LANGUAGE_CODE),
            'prices': self.get_prices(request),
            'environ': settings.ENVIRON,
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
            'facebook_ids': facebook_ids(),
            'elsa_info': ELSA_INFO,
            'environ': settings.ENVIRON,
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
            'facebook_ids': facebook_ids(),
            'elsa_info': ELSA_INFO,
            'environ': settings.ENVIRON,
        })


class FBInboxEN(View):
    def get(self, request):
        country = get_ip(request)
        if (country == 'VN'):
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
            'facebook_ids': facebook_ids(),
            'elsa_info': ELSA_INFO,
            'environ': settings.ENVIRON,
        })


class EPower(View):
    def get(self, request):
        return render(request, 'pages/epower.html', {
            'deal_name': "E-Power",
            'discount_code': "E-Power",
            'paypal_ID': "WN65U5JL597G2",
            'elsa_info': ELSA_INFO,
            'environ': settings.ENVIRON,
        })


class FacebookEN(View):
    def get(self, request):
        country = get_ip(request)
        if (country == 'VN'):
            page_template = 'promo_campaigns/new_holiday_vn_template.html'
            paypal_code = "XJMSSCHS29P46"
        # elif(country == 'JP'):
        # 	page_template = 'promo_campaigns/new_holiday_template.html'
        else:
            page_template = 'promo_campaigns/new_holiday_template.html'
        return render(request, page_template, {
            'country': country,
            'deal_name': "Facebook",
            'discount_code': "FacebookSpecialEN",
            'pixel_id': '212966222830033',
            'paypal_code': "USREVDKDKHTP4",
            'facebook_ids': facebook_ids(),
            'elsa_info': ELSA_INFO,
            'environ': settings.ENVIRON,
        })


class FacebookVN(View):
    def get(self, request):
        page_template = 'promo_campaigns/new_holiday_vn_template.html'
        return render(request, page_template, {
            'deal_name': "Facebook",
            'discount_code': "FacebookSpecialVN",
            'pixel_id': '212966222830033',
            'paypal_code': "XJMSSCHS29P46",
            'facebook_ids': facebook_ids(),
            'elsa_info': ELSA_INFO,
            'environ': settings.ENVIRON,
        })


class HolidaySpecial(BaseLandingView):
    def get(self, request):
        country = get_ip(request)
        online_code = ""
        if (country == 'VN') or request.LANGUAGE_CODE == 'vi':
            set_lang(request, 'vi')
            request.LANGUAGE_CODE = 'vi'
            # page_template = 'promo_campaigns/new_holiday_vn_template.html'
            paypal_code = "V47VX83XVKDWN"
            online_code = "EMAVIHO"
            discount_code = online_code
            self.prefix = discount_code
            page_template = 'promo_campaigns/elsa-pro.html'
        elif (country == 'JP') or request.LANGUAGE_CODE == 'ja':
            page_template = 'promo_campaigns/special_jp_template.html'
            paypal_code = "KHGY4WWGH84LW"
            discount_code = "HolidaySpecialJP"
        elif (country == 'IN'):
            page_template = 'promo_campaigns/new_holiday_template.html'
            paypal_code = "RL83BSD4VJQZU" #28,500 to 5,699; 20,00 to 1,599 TODO: need update
            discount_code = "HolidaySpecialIN"
        elif (country == "TH"):
            page_template = "promo_campaigns/new_holiday_template.html"
            paypal_code = "XRHWN6VJJQ448"  # like welcome special
            discount_code = "HolidaySpecialTH"
        else:
            if (country == 'US'):
                paypal_code = 'CGEZT46TV7V26'
                discount_code = "HolidaySpecialUS"
            else:
                paypal_code = "UYLT2LMLEB4XQ"  # 494.99 to 98.99 but 44.99 to 35.99 for one year TODO: fix 1 year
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
            'country': country,
            'elsa_info': ELSA_INFO,
            'lead_source': 'HolidaySpecial',
            'order_description': ORDER_DESCRIPTION.get(request.LANGUAGE_CODE),
            'prices': self.get_prices(request),
            'environ': settings.ENVIRON,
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
            'facebook_ids': facebook_ids(),
            'elsa_info': ELSA_INFO,
            'environ': settings.ENVIRON,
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
            'campaign_img': 'block !important',
            'elsa_info': ELSA_INFO,
            'environ': settings.ENVIRON,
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
            'campaign_img': 'none !important',
            'elsa_info': ELSA_INFO,
            'environ': settings.ENVIRON,
        })


class SuperSaleVN(View):
    def get(self, request):
        page_template = 'promo_campaigns/new_holiday_vn_template.html'
        return render(request, page_template, {
            'pixel_id': "1932551870109661",
            'deal_name': "Elsa Super Sale",
            'discount_code': "ElsaSuperSaleVN",
            'paypal_code': "J7JHVNTAFY4YS",
            'facebook_ids': facebook_ids(),
            'elsa_info': ELSA_INFO,
            'environ': settings.ENVIRON,
        })


class WelcomeSpecialEN(BaseLandingView):
    def get(self, request):
        discount_code = "WelcomeSpecial"
        country = get_ip(request)
        online_code = ""
        hide_lifetime_membership = hide_lifetime(country)
        if (country == 'VN') or request.LANGUAGE_CODE == 'vi':
            set_lang(request, 'vi')
            request.LANGUAGE_CODE = 'vi'
            # page_template = 'promo_campaigns/new_holiday_vn_template.html'
            paypal_code = "VGLGFYH7UBDLW"
            online_code = "EMAVIWE"
            discount_code = online_code
            self.prefix = discount_code
            page_template = 'promo_campaigns/elsa-pro.html'
        elif (country == 'JP') or request.LANGUAGE_CODE == 'ja':
            page_template = 'promo_campaigns/special_jp_template.html'
            paypal_code = "V5P6ARL85JTXC"  # 10980/5900
        elif (country == 'IN'):
            page_template = 'promo_campaigns/new_holiday_template.html'  # like elsa_pro
            paypal_code = "SPMCT5SJFDGKN"  # only one year pacakge at 20,00 to 1599 INR (20%)
        elif (country == "TH"):
            page_template = 'promo_campaigns/new_holiday_template.html' # like elsa_pro
            paypal_code = "VXCNXYXD6Q36L"  # 14,989 to 2,973; 1,599 to 1,439
        else:
            page_template = 'promo_campaigns/new_holiday_template.html'
            paypal_code = "87BYPUDQQW4H2"
        logger.info("User visit landing page Welcome special from country {}".format(country))
        return render(request, page_template, {
            'pixel_id': "1932551870109661",
            'deal_name': "Welcome",
            'discount_code': discount_code,
            'paypal_code': paypal_code,
            'online_code': online_code,
            'country': country,
            'facebook_ids': facebook_ids(),
            'elsa_info': ELSA_INFO,
            'hide_lifetime': hide_lifetime_membership,
            'order_description': ORDER_DESCRIPTION.get(request.LANGUAGE_CODE),
            'prices': self.get_prices(request),
            'lead_source': 'WelcomeSpecial',
            'environ': settings.ENVIRON,
        })


class ElsaProView(BaseLandingView):
    template = 'promo_campaigns/elsa-pro.html'
    prefix = 'WEBENPRO'
    prefix_map = {
        'VN': 'WEBVIPRO',
        'US': 'WEBUSPRO',
        'JP': 'WEBJAPRO',
        'IN': 'WEBINPRO',
        'ID': 'WEBIDPRO'
    }
    extra_promotion = ''
    lead_source = 'homepage'
    deal_name = "App Special"
    country = 'VN'
    web_tracking_lead_source = 'homepage'

    def get(self, request):
        return self._get(request)

    def _get(self, request):
        language = translation.get_language()
        country = get_ip(request)
        if country == 'US':  # usd country (IP first)
            self.country = 'US'
        elif language == 'vi':  # local currency (lang first)
            self.country = 'VN'
        elif language == 'ja':
            self.country = 'JP'
        elif language == 'hi':
            self.country = 'IN'
        elif language == 'id':
            self.country = 'ID'
        else:
            self.country = country
        self.web_tracking_lead_source = request.GET.get('lead_source', self.web_tracking_lead_source)
        self.prefix = self.prefix_map.get(self.country, self.prefix)
        return self.render(request, self.country)

    def render(self, request, country):
        return render(request, self.template, {
            'extra_promotion': self.extra_promotion,
            'deal_name': self.deal_name,
            'discount_code': self.prefix,
            'online_code': self.prefix,
            'lead_source': self.lead_source,
            'web_tracking_lead_source': self.web_tracking_lead_source,
            'special_bogo_display': 'none !important;',
            'facebook_ids': facebook_ids(),
            'country': country,
            'device': 'iPhone',
            'elsa_info': ELSA_INFO,
            'prices': self.get_prices(request),  # base on self.prefix
            'order_description': ORDER_DESCRIPTION.get(request.LANGUAGE_CODE),
            'environ': settings.ENVIRON,
            'branch_io_key': settings.BRANCH_IO_KEY,
        })


class ReferralView(ElsaProView):
    lead_source = 'REFERRAL'
    web_tracking_lead_source = 'REFERRAL'
    country = 'VN'
    lang = 'vi'

    @staticmethod
    def create_referral_id(user_id):
        pass

    @pf.run_async_in_thread
    def save_referral_id(self, referral_id, user_id, referral_link):
        obj, created = Referral.get_or_create(referral_id=referral_id, user_id=user_id, referral_link=referral_link)
        if not created:
            old_user = obj.user_id
            if old_user != user_id:
                logger.warning(f'duplicated referral id {referral_id} new user_id {user_id} old user_id {old_user}')
                email.send_mail(['hung.vu@elsanow.io', 'khoa.tran@elsanow.io'], 'REFFERAL',
                                f'duplicated referral id {referral_id} new user_id {user_id} old user_id {old_user}')

    def get_referral_id(self, encoded_string):
        try:
            data = json.loads(base64.b64decode(encoded_string))
            referral_link = data['referral_link']
            referral_id = referral_link
            user_id = data['user_id']
            if referral_id and user_id:
                self.save_referral_id(referral_id, user_id)
                return referral_id
        except:
            pass
        return None

    def get(self, request, encoded_string=None):
        if encoded_string:
            referral_id = self.get_referral_id(encoded_string)
            if referral_id:
                set_lang(request, self.lang)
                self.prefix = 'REFVI'
                self.web_tracking_lead_source = f'REFERRAL_{referral_id}'
                return self.render(request, self.country)
        # else
        return self._get(request)

    def post(self, request):
        user_id = request.POST.get('user_id')
        referral_link = request.POST.get('referral_link')
        referral_id = referral_link
        if referral_id and user_id:
            self.save_referral_id(referral_id, user_id, referral_link)

        if referral_id:
            set_lang(request, self.lang)
            self.prefix = 'REFVI'
            self.web_tracking_lead_source = f'REFERRAL_{user_id}'
            return self.render(request, self.country)
        else:
            return self._get(request)


class AppSpecialEN(BaseLandingView):
    template = 'promo_campaigns/elsa-pro.html'
    prefix = 'APPEN01'
    prefix_map = {
        'VN': 'APPVI',
        'US': 'APPUS01',
        'JP': 'APPJA01',
        'IN': 'APPIN01',
        'TH': 'APPTH01',
        'BR': 'APPBR01',
    }
    extra_promotion = ''
    lead_source = 'AppSpecial'
    deal_name = "App Special"
    country = 'VN'
    web_tracking_lead_source = 'AppSpecial'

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
        if country == 'US':
            if device == "iPhone":
                paypal_code = "THVGEBS48992E"
            else:
                paypal_code = "XAEXLDNRL5XEC"
            page_template = 'promo_campaigns/new_holiday_template.html'
        elif country == 'JP' or request.LANGUAGE_CODE == 'ja':
            if device == "iPhone":
                paypal_code = "GHCUA848T8P6W"
            else:
                paypal_code = "VSM8WTHTL2UV2"
            page_template = 'promo_campaigns/special_jp_template.html'
        else:
            self.country = country
            self.web_tracking_lead_source = request.GET.get('lead_source', self.web_tracking_lead_source)
            self.prefix = self.prefix_map.get(self.country, self.prefix)
            print(self.country, self.prefix)
            discount_code = self.prefix
            page_template = 'promo_campaigns/elsa-pro.html'
            paypal_code = ""
        # elif (country == 'IN'):
        #     page_template = 'promo_campaigns/new_holiday_template.html'
        #     paypal_code = "MSHWPYTWTD57C"
        # elif (country == "TH"):
        #     page_template = 'promo_campaigns/new_holiday_template.html'
        #     paypal_code = "Z65DUWK3TE4JC"
        # else:
        #     paypal_code = "PUCPFPHZ3PNSN"
        #     page_template = 'promo_campaigns/new_holiday_template.html'
        logger.info("User visit landing page appspecial from country %s, Paypal code: %s" %
                    (country, paypal_code))
        return render(request, page_template, {
            'deal_name': "App Special",
            'pixel_id': "1932551870109661",
            'online_code': online_code,
            'discount_code': discount_code,
            'paypal_code': paypal_code,
            'special_bogo_display': 'none !important;',
            'facebook_ids': facebook_ids(),
            'country': country,
            'device': device,
            'lead_source': 'AppSpecial',
            'elsa_info': ELSA_INFO,
            'prices': self.get_prices(request),
            'environ': settings.ENVIRON,
            'order_description': ORDER_DESCRIPTION.get(request.LANGUAGE_CODE),
            'web_tracking_lead_source': self.web_tracking_lead_source,
        })