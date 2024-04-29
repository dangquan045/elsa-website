###################### DISCOUNT CAMPAIGNS ######################################
import base64

from django.conf import settings
from django.shortcuts import render, redirect
from django.utils import translation
from django.views import View

from api.models import Referral
from configuration.data import get_elsa_info, configuration
from elsawebsite.discount_plan import ORDER_DESCRIPTION
from elsawebsite.utils import email
from helper import profile as pf
from .utils import *
from .landing_views import BaseLandingView
from .utils.security import login_api, signup_api
from .utils.template_cache import elsa_cache

logger = logging.getLogger(__name__)


class ProductPageRedirectTo(View):
    def get(self, request):
        return redirect('product')


class EmaPageRedirectTo(View):
    def get(self, request):
        return redirect('/ema/holiday-special/')


class Mutsuo(View):
    def get(self, request):
        return render(request, 'promo_campaigns/special_jp_template.html', {
            'deal_name': "E-E-LEARNING",
            'discount_code': "EELEARNING",
            'paypal_code': "2TUDGGLRH44YE",
            'special_bogo_display': 'none !important;',
            'facebook_ids': facebook_ids(),
            'elsa_info': get_elsa_info(),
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
            'elsa_info': get_elsa_info(),
            'environ': settings.ENVIRON,
        })


# class AppSpecialVN(View):
#     def get(self, request):
#         page_template = 'promo_campaigns/new_holiday_vn_template.html'
#         return render(request, page_template, {
#             'pixel_id': "1932551870109661",
#             'deal_name': "App Special",
#             'discount_code': "APPVI",
#             'online_code': "APPVI",
#             'paypal_code': "VF6DFYDBH2M8Q",
#             'special_bogo_display': 'none !important;',
#             'facebook_ids': facebook_ids(),
#             'elsa_info': get_elsa_info(),
#             'environ': settings.ENVIRON,
#         })


# class AppSpecialCd3(View):
#     def get(self, request):
#         page_template = 'promo_campaigns/appspecial-cd3.html'
#         return render(request, page_template, {
#             'pixel_id': "1932551870109661",
#             'deal_name': "App Special",
#             'discount_code': "APPVI02",
#             'online_code': "APPVI",
#             'paypal_code': "VF6DFYDBH2M8Q",
#             'special_bogo_display': 'none !important;',
#             'facebook_ids': facebook_ids(),
#             'elsa_info': get_elsa_info(),
#             'environ': settings.ENVIRON,
#         })


# class AppSpecialCd4(View):
#     def get(self, request):
#         page_template = 'promo_campaigns/appspecial-cd4.html'
#         return render(request, page_template, {
#             'pixel_id': "1932551870109661",
#             'deal_name': "App Special",
#             'discount_code': "APPVI03",
#             'online_code': "APPVI",
#             'paypal_code': "YN6AHRJX9PJE4",
#             'special_bogo_display': 'none !important;',
#             'facebook_ids': facebook_ids(),
#             'elsa_info': get_elsa_info(),
#             'environ': settings.ENVIRON,
#         })


# class XmasSpecial(View):
#     def get(self, request):
#         country = get_ip(request)
#         if (country == 'VN'):
#             page_template = 'promo_campaigns/xmas_template_appspecial.html'
#             paypal_code = "VF6DFYDBH2M8Q"
#             discount_code = "EMAVIXM"
#         elif (country == 'JP'):
#             page_template = 'promo_campaigns/xmas_template_jp_appspecial.html'
#             paypal_code = "8RMNU457L6Q8G"
#             discount_code = "EMAJPXM"
#         else:
#             page_template = 'promo_campaigns/xmas_template_en_appspecial.html'
#             paypal_code = "PUCPFPHZ3PNSN"
#             discount_code = "EMAENXM"
#         return render(request, page_template, {
#             'deal_name': "Xmas Special",
#             'discount_code': discount_code,
#             'paypal_code': paypal_code,
#             'special_bogo_display': 'none !important;',
#             'elsa_info': get_elsa_info(),
#             'environ': settings.ENVIRON,
#         })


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
            'elsa_info': get_elsa_info(),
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
            'elsa_info': get_elsa_info(),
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
            'elsa_info': get_elsa_info(),
            'environ': settings.ENVIRON,
        })


class EPower(View):
    def get(self, request):
        return render(request, 'pages/epower.html', {
            'deal_name': "E-Power",
            'discount_code': "E-Power",
            'paypal_ID': "WN65U5JL597G2",
            'elsa_info': get_elsa_info(),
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
            'elsa_info': get_elsa_info(),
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
            'elsa_info': get_elsa_info(),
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
            'elsa_info': get_elsa_info(),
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
            'elsa_info': get_elsa_info(),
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
            'elsa_info': get_elsa_info(),
            'environ': settings.ENVIRON,
        })


class ElsaProView(BaseLandingView):
    pixel_id = ''
    template = 'promo_campaigns/elsa-pro-new.html'  # TODO: repair JP translation using weblio_new_paypal.html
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
    country = ''  # rest of the world
    specified_country = ''
    specified_language = ''
    web_tracking_lead_source = 'homepage'
    hide_lifetime_membership = False
    page_id = ''
    show_lang_filter = False

    def _set_language(self, request):
        set_lang(request, self.specified_language)

    def get(self, request, *args, **kwargs):

        path = request.path
        if '/for-elsa-check-only/' in path:
            language = request.GET.get('_lang_', translation.get_language())
            if language == 'vi':  # local currency (lang first)
                self.country = 'VN'
            elif language == 'ja':
                self.country = 'JP'
            elif language == 'hi':
                self.country = 'IN'
            elif language == 'id':
                self.country = 'ID'
            elif language == 'th':
                self.country = 'TH'
            elif language in ('es', 'br'):
                self.country = 'BR'
            elif language == 'en-us':
                self.country = 'US'
            set_lang(request, language)
        else:
            if self.specified_country:
                self.country = self.specified_country
            else:
                country = request.GET.get('_country_', get_ip(request))
                self.country = country
            self._set_language(request)
        return self._get(request)

    def _set_template(self, country, language):
        if country == 'JP':
            self.template = 'pages/weblio_new_paypal-new.html'

    def _get(self, request):
        self.web_tracking_lead_source = request.GET.get('lead_source', self.web_tracking_lead_source)
        self.prefix = self.prefix_map.get(self.country, self.prefix)
        return self.render(request)

    def render(self, request):
        self._set_template(self.country, translation.get_language())
        return render(request, self.template, {
            'pixel_id': self.pixel_id,
            'extra_promotion': self.extra_promotion,
            'deal_name': self.deal_name,
            'discount_code': self.prefix,
            'online_code': self.prefix,
            'lead_source': self.lead_source,
            'web_tracking_lead_source': self.web_tracking_lead_source,
            'special_bogo_display': 'none !important;',
            'facebook_ids': facebook_ids(),
            'country': self.country,
            'page_id': self.page_id,
            'device': 'iPhone',
            'elsa_info': get_elsa_info(),
            'prices': self.get_prices(request),  # base on self.prefix
            'order_description': ORDER_DESCRIPTION.get(request.LANGUAGE_CODE),
            'environ': settings.ENVIRON,
            'branch_io_key': settings.BRANCH_IO_KEY,
            'hide_lifetime': None if not self.hide_lifetime_membership else hide_lifetime(self.country),
            'show_lang_filter': self.show_lang_filter,
            'configuration_global': configuration(),
            'query_json': self.get_query_json(request),
            # 'login_url': login_api(),
            # 'signup_url': signup_api(),
        })


class ReferralView(ElsaProView):
    template = 'promo_campaigns/elsa-pro-new.html'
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
                email.send_mail(settings.ADMIN_MAILS, 'REFFERAL',
                                f'duplicated referral id {referral_id} new user_id {user_id} old user_id {old_user}',
                                bcc_to_admins=False)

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
                return self.render(request)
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
            return self.render(request)
        else:
            return self._get(request)


class AppSpecialEN(ElsaProView):
    template = 'promo_campaigns/elsa-pro-new.html'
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
    country = ''
    web_tracking_lead_source = 'AppSpecial'


class AppSpecialVN(AppSpecialEN):
    specified_country = 'VN'
    specified_language = 'vi'


class HolidaySpecial(ElsaProView):
    template = 'promo_campaigns/elsa-pro-new.html'
    prefix = 'EMAENHO'
    prefix_map = {
        'VN': 'EMAVIHO',
        'US': 'EMAUSHO',
        'JP': 'EMAJAHO',
        'IN': 'EMAINHO',
        'TH': 'EMATHHO',
    }
    extra_promotion = ''
    lead_source = 'HolidaySpecial'
    deal_name = "Holiday Special"
    country = ''
    web_tracking_lead_source = 'HolidaySpecial'


class HolidaySpecialVN(HolidaySpecial):
    specified_country = 'VN'
    specified_language = 'vi'


class EmailSpecialEN(ElsaProView):
    pixel_id = "1932551870109661"
    template = 'promo_campaigns/elsa-pro-new.html'
    prefix = 'EMAENEM'
    prefix_map = {
        'VN': 'EMAVIEM',
        'US': 'EMAUSEM',
        'JP': 'EMAJAEM',
        'IN': 'EMAINEM',
        'TH': 'EMATHEM',
    }
    extra_promotion = ''
    lead_source = 'EmailSpecial'
    deal_name = "Email Special"
    country = ''
    web_tracking_lead_source = 'EmailSpecial'


class EmailSpecialVN(EmailSpecialEN):
    specified_country = 'VN'
    specified_language = 'vi'


class Day7SpecialEN(ElsaProView):
    pixel_id = "1932551870109661"
    template = 'promo_campaigns/elsa-pro-new.html'
    prefix = 'EMAEND7'
    prefix_map = {
        'VN': 'EMAVID7',
        'US': 'EMAUSD7',
        'JP': 'EMAJAD7',
        'IN': 'EMAIND7',
    }
    extra_promotion = ''
    lead_source = 'day7special'
    deal_name = "Day 7"
    country = ''
    web_tracking_lead_source = 'day7special'


class Day7SpecialVN(Day7SpecialEN):
    specified_country = 'VN'
    specified_language = 'vi'


class WelcomeSpecialEN(ElsaProView):
    pixel_id = "1932551870109661"
    template = 'promo_campaigns/elsa-pro-new.html'
    prefix = 'EMAENWE'
    prefix_map = {
        'VN': 'EMAVIWE',
        'US': 'EMAUSWE',
        'JP': 'EMAJAWE',
        'IN': 'EMAINWE',
    }
    extra_promotion = ''
    lead_source = 'WelcomeSpecial'
    deal_name = "Welcome"
    country = ''
    web_tracking_lead_source = 'WelcomeSpecial'
    hide_lifetime_membership = True
    # TODO hide lifetime like  'promo_campaigns/new_holiday_template.html'


class CEOSpecialEN(ElsaProView):
    pixel_id = "1932551870109661"
    template = 'promo_campaigns/elsa-pro-new.html'
    prefix = 'EMAENCE'
    prefix_map = {
        'VN': 'EMAVICE',
        'US': 'EMAUSCE',
        'JP': 'EMAJACE',
        'IN': 'EMAINCE',
    }
    extra_promotion = ''
    lead_source = 'ceospecial'
    deal_name = "CEO GIFT"
    country = ''
    web_tracking_lead_source = 'ceospecial'


class CEOSpecialVN(CEOSpecialEN):
    specified_country = 'VN'
    specified_language = 'vi'


class AppSpecialnpl(ElsaProView):
    prefix = 'APPJAPL'
    prefix_map = {
        'JP': 'APPJAPL',
    }
    extra_promotion = ''
    lead_source = 'AppSpecialnpl'
    deal_name = "App Special"
    country = 'JP'
    specified_country = 'JP'
    specified_language = 'ja'
    web_tracking_lead_source = 'AppSpecialnpl'
    hide_lifetime_membership = False
    template = 'promo_campaigns/elsa-pro-new.html'


class AppSpecialnph(ElsaProView):
    prefix = 'APPJAPH'
    prefix_map = {
        'JP': 'APPJAPH',
    }
    extra_promotion = ''
    lead_source = 'AppSpecialnph'
    deal_name = "App Special"
    country = 'JP'
    specified_country = 'JP'
    specified_language = 'ja'
    web_tracking_lead_source = 'AppSpecialnph'
    hide_lifetime_membership = False
    template = 'promo_campaigns/elsa-pro-new.html'


class Promembership(ElsaProView):
    pass


@elsa_cache
class MainPro(ElsaProView):
    prefix = 'PROSUBEN'
    prefix_map = {
        'VN': 'PROSUBEN',
        'US': 'PROSUBEN',
        'JP': 'PROSUBJA',
        'IN': 'PROSUBEN',
        'ID': 'PROSUBEN'
    }
    lead_source = 'PRODUCT'
    # specified_language = 'en'
    available_languages = ['en']
    show_lang_filter = False
    template = 'promo_campaigns/main/pro_sub.html'
    page_id = 'main-website-product'

    def _set_language(self, request):
        if self.specified_language:
            set_lang(request, self.specified_language)
        elif translation.get_language() not in self.available_languages:
            set_lang(request, 'en')

    def _set_template(self, country, language):
        # if country == 'JP':
        #     # Still missing ja translation
        #     self.template = 'pages/weblio_new_paypal-new.html'
        pass

@elsa_cache
class JapanHomepage(ElsaProView):
    lead_source = 'Affiliate_JapanTWP'
    available_languages = ['ja']
    show_lang_filter = False
    template = 'promo_campaigns/jp_homepage/homepage.html'
    page_id = 'japantwp'

    def _set_language(self, request):
        if self.specified_language:
            set_lang(request, self.specified_language)
        elif translation.get_language() not in self.available_languages:
            set_lang(request, 'ja')


class WelcomeEmail(ElsaProView):
    template = 'promo_campaigns/welcome_email_lp.html'
