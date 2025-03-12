import logging
from elsawebsite.landing_views import LandingPageByLanguage
from elsawebsite.utils.template_cache import elsa_cache
from elsawebsite.utils.website import CURRENCY_BY_LANG
from django.shortcuts import redirect

logger = logging.getLogger(__name__)

DEFAULT_PAYMENT = '/payment/new-payment'
NON_COD_PAYMENT = '/payment/payment-noncod'
VN_AFFILIATE_PAYMENT = '/payment/new-payment-vn-aff'
# NO_ONLINE_PAYMENT = '/payment/new-payment-no-online'
NO_TRACKING_PAYMENT = '/payment/new-payment-discount'
DEFAULT_PREFIX = 'VNTEL'


@elsa_cache
class LandingPageInf(LandingPageByLanguage):
    # Base View that's using language to determine (currency, prefix)
    get_template = 'vn/new_index_to_discount_affiliate-new.html'
    lead_source = "Affiliate_general"
    payment_url = VN_AFFILIATE_PAYMENT
    prefix = 'INFEN'
    prefixes = {
        'vi': 'INFVN',
        'en': 'INFEN',
        'ja': 'INFJA',
        'id': 'INFID',
        'hi': 'INFIN',
        'es': 'INFES',
        'br': 'INFBR',
        'en-us': 'INFUS',
    }
    memberships = ("lifetime_membership", "one_year_credit", "six_months_credit", "three_months_credit")
    memberships_lang = {
        'vi': memberships,
        'en': ("lifetime_membership", "one_year_credit", "three_months_credit"),
        'ja': ("one_year_credit", "three_months_credit", "one_month_credit"),
        'id': ("lifetime_membership", "one_year_credit", "three_months_credit"),
        'hi': ("one_year_credit", "three_months_credit", "one_month_credit"),
        'es': ("lifetime_membership", "one_year_credit", "three_months_credit", "one_month_credit"),
        'br': ("lifetime_membership", "one_year_credit", "three_months_credit", "one_month_credit"),
        'en-us': ("one_year_credit", "three_months_credit", "one_month_credit"),
    }
    url = '/inf'
    extra_param = {
        "show_lang": False
    }

    currency = 'usd'
    lang = ''  # specific language to set
    currencies = CURRENCY_BY_LANG

    def get_extra_param(self, request):
        if request.LANGUAGE_CODE.lower() == 'es':
            return {
                'extra_info': {
                    'hide_discount_button': True
                }
            }
        return {}

    def _get_template(self, request):
        if request.LANGUAGE_CODE.lower() == 'br':
            return 'vn/new_index_to_discount_br-new.html'
        if request.LANGUAGE_CODE.lower() == 'hi':
            return 'vn/new_index_to_discount_in.html'
        if request.LANGUAGE_CODE.lower() == 'id':
            return 'vn/new_index_to_discount_id.html'
        if request.LANGUAGE_CODE.lower() == 'vi':
            return 'vn/new_index_to_discount_affiliate_vn.html'
        return self.get_template

    def get_basic_param(self, request):
        facebook_adset = request.GET.get('utm_medium', '')
        source = request.GET.get('utm_source', '')
        campaign = request.GET.get('utm_campaign', '')
        term = request.GET.get('utm_term', '')
        content = request.GET.get('utm_content', '')
        return {
            "facebook_adset": facebook_adset,
            "source": source,
            "campaign": campaign,
            "content": content,
            "term": term,
            # -----------------------------
            'campaign_id': request.GET.get('campaign_id', ''),
            'adset_id': request.GET.get('adset_id', ''),
            'ad_id': request.GET.get('ads_id', ''),
        }

    def get_discount_code(self, request):
        discount_code = request.GET.get('discount_code')
        if discount_code:
            return discount_code
        return self.prefixes.get(request.LANGUAGE_CODE, self.prefix)

    def get_lead_source(self, request, *args, **kwargs):
        return request.GET.get('lead_source', self.lead_source)  # if settings.ENVIRON == 'PROD' else 'DEV-TEST'

    def _get_memberships(self, request):
        return self.memberships_lang.get(request.LANGUAGE_CODE, self.memberships)
    
    def get(self, request):
        print('helllllo')
        return redirect('https://vn.elsaspeak.com', permanent=True)


@elsa_cache
class LandingPageStudent(LandingPageInf):
    lead_source = "Student"
    prefix = 'STUDENTEN'
    prefixes = {
        'vi': 'STUDENTVN',
        'en': 'STUDENTEN',
        'ja': 'STUDENTJA',
        'id': 'STUDENTID',
        'hi': 'STUDENTIN'
    }
    url = '/student'
    extra_param = {
        "show_lang": False,
        # "show_discount": "STUDENT",
        # "show_discount_percent": "15",
    }


@elsa_cache
class LandingPageBaseInf(LandingPageInf):
    get_template = 'vn/new_index_to_discount_affiliate-new.html'
    lead_source = "Affiliate_general"
    payment_url = VN_AFFILIATE_PAYMENT
    prefix = 'INFENBA'
    prefixes = {
        'vi': 'INFVNBA',
        'en': 'INFENBA',
        'ja': 'INFJABA',
        'id': 'INFIDBA',
        'hi': 'INFINBA',
        'es': 'INFESBA',
        'br': 'INFBRBA',
        'en-us': 'INFUSBA',
    }
    memberships = ("lifetime_membership", "one_year_credit", "six_months_credit", "three_months_credit")
    memberships_lang = {
        'vi': memberships,
        'en': ("one_year_credit", "three_months_credit", "one_month_credit"),
        'ja': ("one_year_credit", "three_months_credit", "one_month_credit"),
        'id': ("lifetime_membership", "one_year_credit", "three_months_credit"),
        'hi': ("one_year_credit", "three_months_credit", "one_month_credit"),
        'es': ("one_year_credit", "three_months_credit", "one_month_credit"),
        'br': ("one_year_credit", "three_months_credit", "one_month_credit"),
        'en-us': ("one_year_credit", "three_months_credit", "one_month_credit"),
    }
    url = '/base/inf'
    extra_param = {
        "show_lang": False
    }


# class LandingPageAffiliate(LandingPageInf):
#     get_template = 'vn/new_index_to_discount-new.html'
#     lead_source = "AFF"
#     prefix = 'AFFEN'
#     prefixes = {
#         'vi': 'AFFVN',
#         'en': 'AFFEN',
#         'ja': 'AFFJA',
#         'id': 'AFFID',
#         'es': 'AFFES',
#         'br': 'AFFBR',
#     }
#     url = '/aff'
#
#     def _get_template(self, request):
#         return self.get_template


@elsa_cache
class LandingPageShareASale(LandingPageInf):
    get_template = 'vn/new_index_to_discount_affiliate-new.html'
    lead_source = "AFFSHAREASALE"
    prefix = 'INFSHARE'
    memberships = ("lifetime_membership", "one_year_credit", "one_month_credit", "three_months_credit")
    url = '/shareasale'
    extra_param = {
        "show_lang": False
    }
    lang = 'en'
