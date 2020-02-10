import logging
from django.shortcuts import render
from django.views import View

from elsawebsite.utils import ELSA_INFO

logger = logging.getLogger('logdna')

DEFAULT_PAYMENT = '/new-payment'
NON_COD_PAYMENT = '/payment-noncod'
# NO_ONLINE_PAYMENT = '/new-payment-no-online'
NO_TRACKING_PAYMENT = '/new-payment-discount'
DEFAULT_PREFIX = 'TELVI'


class BaseLandingView(View):
    get_template = ''
    lead_source = ''
    payment_url = DEFAULT_PAYMENT
    prefix = DEFAULT_PREFIX
    url = ''

    def get(self, request):
        facebook_adset = request.GET.get('utm_medium', '')
        source = request.GET.get('utm_source', '')
        campaign = request.GET.get('utm_campaign', '')
        term = request.GET.get('utm_term')
        content = request.GET.get('utm_content')
        logger.info(f"User visit landing page {self.url} from adset: {facebook_adset} - "
                    f"source: {source} - campaign: {campaign} - term: {term} - content: {content}")
        return render(request, self.get_template, {"facebook_adset": facebook_adset,
                                                    "source": source,
                                                    "campaign": campaign,
                                                    "content": content,
                                                    "term": term,
                                                    # -----------------------------
                                                    'campaign_id': request.GET.get('campaign_id'),
                                                    'adset_id': request.GET.get('adset_id'),
                                                    'ad_id': request.GET.get('ad_ids'),
                                                    # -----------------------------
                                                    "discount_code": self.prefix,
                                                    "lead_source": self.lead_source,
                                                    'payment_url': self.payment_url,
                                                    'elsa_info': ELSA_INFO
                                                    })


class ElsaVN(BaseLandingView):
    get_template = 'vn/new_index.html'
    lead_source = "LP1"
    url = '/vn'


class NhatNgheTinh(ElsaVN):
    lead_source = "thaygiaoThuong"
    url = '/NhatNgheTinh'


# class ElsaVNCOD(BaseLandingView):
#     template = 'vn/new_index_cod.html'
#     lead_source = "Promo-BlackFri"
#     payment_url = '/new-payment-cod-blackfriday'
#     url = '/vn-blackfriday'


class LandingPageDiscount(BaseLandingView):
    get_template = 'vn/new_index_to_discount.html'
    lead_source = "Affiliate"
    payment_url = NO_TRACKING_PAYMENT
    prefix = 'INFVN'
    url = '/inf'


class ElsaVNAT(BaseLandingView):
    get_template = 'vn/vn_at.html'
    lead_source = "AT"
    url = '/vn-at'


class ElsaVNSPECIAL(BaseLandingView):
    get_template = 'vn/vn_alternate_options.html'
    lead_source = 'LP2'
    url = '/vn-special'

class ElsaBDLandng(BaseLandingView):
    get_template = 'vn/vn_bd.html'
    lead_source = 'LP2'
    url = '/bd'
    prefix = 'BD'


class ElsaVNSPECIALGOOGLE(BaseLandingView):
    get_template = 'vn/vn_alternate_options_google.html'
    lead_source = 'LP02-google'
    url = '/vn-google'
    payment_url = '/new-payment-google'


class Adgo(BaseLandingView):
    get_template = 'vn/agency/adgo.html'
    lead_source = "OP"
    url = '/op'
    payment_url = NON_COD_PAYMENT


class OnlinePayment(BaseLandingView):
    get_template = 'vn/online_payment.html'
    lead_source = "OP1"
    url = '/op1'
    payment_url = NON_COD_PAYMENT


class FamilyPromotion(BaseLandingView):
    get_template = 'vn/family_promotion.html'
    lead_source = "lp5-bame"
    url = '/lp5-bame'


class LearnWithAI(BaseLandingView):
    get_template = 'vn/learn_with_ai.html'
    lead_source = "LP08"
    url = '/hoctienganhvoiai'


class SpeakWithAI(BaseLandingView):
    get_template = 'vn/speak_with_ai.html'
    lead_source = "LP10"
    url = '/noitienganhvoiai'


class LearningEnglish(BaseLandingView):
    get_template = 'vn/lp12_chuantienganh.html'
    lead_source = "LP12"
    url = '/chuantienganh'
