import logging

from django.contrib.auth.models import User
from django.shortcuts import render
from django.views import View
from .utils import *

logger = logging.getLogger('logdna')


class BaseLandingView(View):
    get_template = 'vn/new_index.html'
    lead_source = "LP1"
    payment_url = '/new-payment'
    prefix = 'TELVI'
    url = '/vn'

    def get(self, request):
        facebook_adset = request.GET.get('utm_medium', '')
        source = request.GET.get('utm_source', '')
        campaign = request.GET.get('utm_campaign', '')
        term = request.GET.get('utm_term')
        content = request.GET.get('utm_content')
        logger.info(f"User visit landing page {self.url} from adset: {facebook_adset} - "
                    f"source: {source} - campaign: {campaign} - term: {term} - content: {content}")
        return render(request, self.get_template , {"facebook_adset": facebook_adset,
                                                    "source": source,
                                                    "campaign": campaign,
                                                    "content": content,
                                                    "term": term,
                                                    "discount_code": self.prefix,
                                                    "lead_source": self.lead_source,
                                                    'payment_url': self.payment_url,
                                                    })


class LandingPageDiscount(BaseLandingView):
    get_template = 'vn/new_index_to_discount.html'
    lead_source = "Affiliate"
    payment_url = '/new-payment-discount'
    prefix = 'INFVN'
    url = '/inf'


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


class ElsaVNSPECIAL(BaseLandingView):
    get_template = 'vn/vn_alternate_options.html'
    lead_source = 'LP2'
    url = 'vn-special'
    payment_url = '/new-payment'
    prefix = 'TELVI'


class ElsaVNSPECIALGOOGLE(ElsaVNSPECIAL):
    get_template = 'vn/vn_alternate_options_google.html'
    lead_source = 'LP02-google'
    url = 'vn-google'
    payment_url = '/new-payment-google'
    prefix = 'TELVI'


class ElsaVN(BaseLandingView):
    template = 'vn/new_index.html'
    lead_source = "LP1"
    payment_url = '/new-payment'
    prefix = 'TELVI'
    url = '/vn'


# class ElsaVNCOD(ElsaVN):
#     template = 'vn/new_index_cod.html'
#     lead_source = "Promo-BlackFri"
#     url = '/vn-blackfriday'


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
