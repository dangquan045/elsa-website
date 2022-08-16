import json
import logging

from django.conf import settings
from django.shortcuts import render
from django.views import View

from configuration.data import get_elsa_info, configuration
from elsawebsite.utils import set_lang
from elsawebsite.discount_plan import DiscountFirst, ORDER_DESCRIPTION
from elsawebsite.utils.province import get_vn_provinces
from elsawebsite.utils.payment_portal import get_payment_product
from elsawebsite.utils import s3

logger = logging.getLogger(__name__)

DEFAULT_PAYMENT = '/payment/new-payment'
NON_COD_PAYMENT = '/payment/payment-noncod'
VN_AFFILIATE_PAYMENT = '/payment/new-payment-vn-aff'
# NO_ONLINE_PAYMENT = '/payment/new-payment-no-online'
NO_TRACKING_PAYMENT = '/payment/new-payment-discount'
DEFAULT_PREFIX = 'TELVI'


def _format_number(num):
    if num % 1 == 0:
        return int(num)
    else:
        return num


def _inject_payment_prices(discount_code, products):
    json_data = get_payment_product(discount_code)
    print(f'json_payment_products {json_data}')
    if json_data['status_code'] == 200:
        product_dict = json.loads(json_data['content'])
        if len(product_dict) > 0:
            for product in product_dict:
                if product['type'] == 'subscription':
                    # add new {'subscription': {}, 'trial_period_days': {}}
                    if 'subscription' not in products:
                        products['subscription'] = {}
                        products['trial_period_days'] = {}
                    # rewrite price
                    package_name = product['interval'] + '_credit'
                    if (package_name in products['base_prices']) and (products['currency'] == product['currency']):
                        products['base_prices'][package_name] = _format_number(product['base_price'])
                        products['discount_percent'][package_name] = product['discount_percent']
                        products['discount_prices'][package_name] = _format_number(product['price'])
                        products['subscription'].update({package_name: product['id']})
                        products['trial_period_days'].update({package_name: product['trial_period_days']})
                elif product['type'] == 'onetime' and product['interval'] == 'lifetime':
                    # rewrite price
                    package_name = 'lifetime_membership'
                    if (package_name in products['base_prices']) and (products['currency'] == product['currency']):
                        products['base_prices'][package_name] = _format_number(product['base_price'])
                        products['discount_percent'][package_name] = product['discount_percent']
                        products['discount_prices'][package_name] = _format_number(product['price'])
                        products['onetime'] = {
                            package_name: product['id']
                        }
            # convert usd
            products = s3.update_usd_to_product_data(products)
    print(f'inject_payment_prices {discount_code} {products}')
    return products


class BaseLandingView(View):
    get_template = ''
    lead_source = ''
    payment_url = DEFAULT_PAYMENT
    prefix = DEFAULT_PREFIX
    currency = 'usd'
    lang = ''  # no specific language
    currencies = {
        'vi': 'vnd',
        'en': 'usd',
        'ja': 'jpy',
        'id': 'Rp',
        'en-us': 'usd',
        'en-ca': 'cad',
        'es': 'usd',
        'br': 'brl',
        'th': 'thb',
    }
    prefixes = {}
    url = ''
    extra_param = {}
    memberships = []
    memberships_lang = {}

    def get_extra_param(self, request):
        return {}

    def get_basic_param(self, request):
        facebook_adset = request.GET.get('utm_medium', '')
        source = request.GET.get('utm_source', '')
        campaign = request.GET.get('utm_campaign', '')
        term = request.GET.get('utm_term', '')
        content = request.GET.get('utm_content', '')
        logger.info(f"User visit landing page {self.url} from adset: {facebook_adset} - "
                    f"source: {source} - campaign: {campaign} - term: {term} - content: {content}")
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

    def get_prices(self, request):
        currency = self.currencies.get(request.LANGUAGE_CODE, self.currency)
        discount_code = self.get_discount_code(request)
        discount_first = DiscountFirst(discount_code, currency)
        return _inject_payment_prices(discount_code, discount_first.plan)

    def get_lead_source(self, request, *args, **kwargs):
        return request.GET.get('lead_source', self.lead_source)  # if settings.ENVIRON == 'PROD' else 'DEV-TEST'

    def _get_template(self, request):
        return self.get_template

    def _get_memberships(self, request):
        return self.memberships_lang.get(request.LANGUAGE_CODE, self.memberships)

    def get(self, request, *args, **kwargs):
        set_lang(request, self.lang)
        discount_code = self.get_discount_code(request)
        lead_source = self.get_lead_source(request, *args, **kwargs)
        currency = self.currencies.get(request.LANGUAGE_CODE, self.currency)
        memberships = self._get_memberships(request)
        return render(request,
                      self._get_template(request),
                      {
                          **self.get_basic_param(request),
                          **self.get_extra_param(request),
                          # -----------------------------
                          'environ': settings.ENVIRON,
                          'discount_code': discount_code,
                          'lead_source': lead_source,
                          'currency': currency,
                          'memberships': memberships,
                          'membership': memberships[0] if len(memberships) > 0 else 'lifetime_membership',
                          'payment_url': self.payment_url,
                          'elsa_info': get_elsa_info(),
                          'configuration_global': configuration(),
                          **self.extra_param,
                          'prices': self.get_prices(request),
                          'order_description': ORDER_DESCRIPTION.get(request.LANGUAGE_CODE),
                          'display_discount': {
                              'OL': {
                                  'can_apply': True,
                                  'code': '',
                                  'value': '',
                              }
                          },
                      })


class QuantityPayment(BaseLandingView):
    get_template = 'vn/quantity_payment/option-1.html'
    lead_source = 'QUANTITY'
    lang = 'vi'
    multiple = True
    memberships = ["lifetime_membership", "one_year_credit", "six_months_credit", "three_months_credit",
                   "one_month_credit",
                   # "oxford_elementary",
                   ]

    def get_extra_param(self, request):
        member_quantity = request.GET.get('member_quantity', '{"lifetime_membership":"1"}')
        membership = request.GET.get('membership', '')
        order = request.GET.get('order', '')
        if membership:
            list_membership = membership.split(',')
            first_package = {
                list_membership[0]: 1
            }
            member_quantity = json.dumps(first_package)
        if order:
            member_quantity = order
        is_extra_member = request.GET.get('is_extra_member', 0)
        member_quantity_json = json.loads(member_quantity)
        return {'member_quantity': member_quantity_json,
                'check_discount_url': '/payment/check-discount-multi',
                'is_extra_member': is_extra_member,
                'vn_provinces': get_vn_provinces(),
                'multiple': self.multiple,
                }


class QuantityPaymentAllPackages(QuantityPayment):
    def get_extra_param(self, request):
        _ = super().get_extra_param(request)
        _.update({
            'is_extra_member': 1,
            'list_membership': ','.join(self.memberships)
        })

        return _


class ShoppingCart(BaseLandingView):
    get_template = 'vn/quantity_payment/multiple.html'
    lead_source = 'QUANTITY'
    lang = 'vi'
    multiple = True
    memberships = ["lifetime_membership",
                   "one_year_credit",
                   "six_months_credit",
                   "three_months_credit",
                   "one_month_credit",
                   ]

    def get_extra_param(self, request):
        return {
            'vn_provinces': get_vn_provinces(),
            'multiple': self.multiple,
        }


class CSR(ShoppingCart):
    lead_source = 'MKT_Campaign_CSR'
    multiple = False
    memberships = ["lifetime_membership", "one_year_credit", "six_months_credit", "three_months_credit"]


class CSR2(ShoppingCart):
    lead_source = 'MKT_Campaign_CSR'
    multiple = False
    memberships = ["lifetime_membership", "one_year_credit", "six_months_credit", "three_months_credit",
                   "one_month_credit"]


class ElsaVN(BaseLandingView):
    get_template = 'vn/new_index.html'
    lead_source = "LP1"
    url = '/vn'
    lang = 'vi'


class NhatNgheTinh(ElsaVN):
    payment_url = VN_AFFILIATE_PAYMENT
    lead_source = "thaygiaoThuong"
    url = '/NhatNgheTinh'


# class ElsaVNCOD(BaseLandingView):
#     template = 'vn/new_index_cod.html'
#     lead_source = "Promo-BlackFri"
#     prefix = 'VNFRIDAY'
#     url = '/vn-blackfriday'
#     # payment_url = '/new-payment-cod-blackfriday'


class LandingPageDiscount(BaseLandingView):
    get_template = 'vn/new_index_to_discount_affiliate-new.html'
    lead_source = "Affiliate"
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


class LandingPageStudent(LandingPageDiscount):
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


class LandingPageBaseInf(LandingPageDiscount):
    get_template = 'vn/new_index_to_discount_affiliate-new.html'
    lead_source = "Affiliate"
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


# class LandingPageAffiliate(LandingPageDiscount):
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


class ElsaVNAT(BaseLandingView):
    get_template = 'vn/vn_at.html'
    lead_source = "AT"
    url = '/vn-at'
    lang = 'vi'


class ElsaVNSPECIAL(BaseLandingView):
    get_template = 'vn/vn_alternate_options.html'
    lead_source = 'LP2'
    url = '/vn-special'
    lang = 'vi'
    memberships = ("one_year_credit", "six_months_credit", "three_months_credit")
    memberships_lang = {
        'vi': memberships,
    }


class ElsaVNSPECIALTWOYEAR(BaseLandingView):
    get_template = 'vn/vn_alternate_options.html'
    lead_source = 'LP18'
    url = '/2y-package'
    lang = 'vi'
    memberships = ("two_years_credit", "one_year_credit")
    memberships_lang = {
        'vi': memberships,
    }


class ElsaVNSPECIALNEWPRICE(BaseLandingView):
    get_template = 'vn/vn_alternate_options.html'
    prefix = 'VNSNP'
    lead_source = 'LP17'
    url = '/new-package'
    lang = 'vi'
    memberships = ("lifetime_membership", "one_year_credit")
    memberships_lang = {
        'vi': memberships,
    }


class ElsaBDLandng(BaseLandingView):
    get_template = 'vn/vn_bd.html'
    lead_source = 'LPBD'
    url = '/bd'
    prefix = 'BD'
    lang = 'vi'


class ElsaVNSPECIALGOOGLE(BaseLandingView):
    get_template = 'vn/vn_alternate_options_google.html'
    lead_source = 'LP02-google'
    url = '/vn-google'
    prefix = 'TELVIGOOGLE'
    lang = 'vi'
    # payment_url = '/new-payment-google'


class Adgo(BaseLandingView):
    get_template = 'vn/agency/adgo.html'
    lead_source = "OP"
    url = '/op'
    payment_url = NON_COD_PAYMENT
    lang = 'vi'


class OnlinePayment(BaseLandingView):
    get_template = 'vn/online_payment.html'
    lead_source = "OP1"
    url = '/op1'
    payment_url = NON_COD_PAYMENT
    lang = 'vi'


class FamilyPromotion(BaseLandingView):
    get_template = 'vn/family_promotion.html'
    lead_source = "lp5-bame"
    url = '/lp5-bame'
    lang = 'vi'


class LearnWithAI(BaseLandingView):
    get_template = 'vn/learn_with_ai.html'
    lead_source = "LP08"
    url = '/hoctienganhvoiai'
    lang = 'vi'


class SpeakWithAI(BaseLandingView):
    get_template = 'vn/speak_with_ai.html'
    lead_source = "LP10"
    url = '/noitienganhvoiai'
    lang = 'vi'


class LearningEnglish(BaseLandingView):
    get_template = 'vn/lp12_chuantienganh.html'
    lead_source = "LP12"
    url = '/chuantienganh'
    lang = 'vi'


class LandingPageShareASale(BaseLandingView):
    get_template = 'vn/new_index_to_discount_affiliate-new.html'
    lead_source = "AFFSHAREASALE"
    prefix = 'INFSHARE'
    memberships = ("lifetime_membership", "one_year_credit", "one_month_credit", "three_months_credit")
    url = '/shareasale'
    extra_param = {
        "show_lang": False
    }
    lang = 'en'
