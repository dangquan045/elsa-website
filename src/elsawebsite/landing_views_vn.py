import json
import logging

from django.conf import settings
from django.shortcuts import render
from django.views import View

from configuration.data import get_elsa_info, configuration
from elsawebsite.landing_views import BaseLandingView
from elsawebsite.utils import set_lang
from elsawebsite.discount_plan import DiscountFirst, ORDER_DESCRIPTION
from elsawebsite.utils.province import get_vn_provinces
from elsawebsite.utils.payment_portal import get_payment_product
from elsawebsite.utils import s3
from elsawebsite.utils.website import CURRENCY_BY_LANG, get_country

logger = logging.getLogger(__name__)

DEFAULT_PAYMENT = '/payment/new-payment'
NON_COD_PAYMENT = '/payment/payment-noncod'
VN_AFFILIATE_PAYMENT = '/payment/new-payment-vn-aff'
# NO_ONLINE_PAYMENT = '/payment/new-payment-no-online'
NO_TRACKING_PAYMENT = '/payment/new-payment-discount'
DEFAULT_PREFIX = 'VNTEL'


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
