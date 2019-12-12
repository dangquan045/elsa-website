import logging

from django.contrib.auth.models import User
from django.shortcuts import render
from django.views import View
logger = logging.getLogger('logdna')


class LandingPageDiscount(View):
    template = 'vn/new_index_to_discount.html'
    lead_source = "LP_Test_Discount"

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
        logger.info(
            "User visit landing page VN from adset: {} - source: {} - campaign: {} - term: {} - content: {}".format(
                facebook_adset, source, campaign, term, content)
        )
        return render(request, self.template, {"facebook_adset": facebook_adset,
                                               "source": source,
                                               "campaign": campaign,
                                               "content": content,
                                               "term": term,
                                               "lead_source": self.lead_source,
                                               "discount_code": "TELVI",
                                               'payment_url': '/new-payment-discount'
                                               })
