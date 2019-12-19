import logging

from django.contrib.auth.models import User
from django.shortcuts import render
from django.views import View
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
