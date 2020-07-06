from django.shortcuts import render
from django.utils.translation import ugettext_lazy
from django.views import View
from django.http import HttpResponseNotFound

from elsawebsite.discount_plan import ORDER_DESCRIPTION
from elsawebsite.landing_views import BaseLandingView
from elsawebsite.promotion_views import ElsaProView
from influencers.models import Influencer
from elsawebsite.utils import ELSA_INFO
import logging

logger = logging.getLogger(__name__)


class Rachel(ElsaProView):
    template = 'promo_campaigns/elsa-pro.html'
    prefix = 'RACHELEN'
    prefix_map = {
        'VN': 'RACHELVI',
        'US': 'RACHELUS',
        # 'JP': 'RACHELJA',
        # 'IN': 'RACHELIN',
        # 'ID': 'RACHELID'
    }
    extra_promotion = ugettext_lazy('Buy Lifetime and get 3-month voucher')


class InfluencerView(BaseLandingView):
    influencers_by_country_templates = {
        'VI': 'pages/misslan_template.html',
        'JA': 'promo_campaigns/japan_template_newprice.html',
        'IN': 'promo_campaigns/india_template_ninety_percent_one_year.html',  # India
        'EN': 'promo_campaigns/english_template_newprice.html',  # Global
        'ID': 'promo_campaigns/indonesia_template.html'  # Indoneisa
    }

    def get(self, request, influencer_id):
        if influencer_id == 'rachel':
            return Rachel().get(request)
        try:
            print(influencer_id)
            influencer = Influencer.objects.get(
                influencer_id=str(influencer_id), active=1
            )
            default_template = 'promo_campaigns/english_template_newprice.html'
            template = ""
            if influencer.template:
                template = influencer.template
            else:
                template = self.influencers_by_country_templates.get(
                    influencer.country, default_template)
            self.prefix = influencer.discount_code
            if influencer.discount_code == "HANASLEXIS":
                discount = "20%"
            else:
                discount = "0%"

            if influencer.discount_code == "INFKINYJA":
                top_sentence = " 生涯プランを購入すると、もう一つ1年間のライセンスが無料でついてきます！ご家族・ご友人にどうぞ！"
            else:
                top_sentence = '<span class="text-success">ELSA PRO </span>で<br/>ネイティブらしい英語を話そう'

            context = {
                "name": influencer.influencer_name,
                "discount_code": influencer.discount_code,
                "paypal_ID": influencer.paypal_id,
                "discount": discount,
                'elsa_info': ELSA_INFO,
                'top_sentence': top_sentence,
                'prices': self.get_prices(request),
                'order_description': ORDER_DESCRIPTION.get(request.LANGUAGE_CODE),
            }

            return render(request, template, context)

        except Exception as e:
            logger.exception("Failed to retrieve influencer with id %s" % influencer_id)
            return HttpResponseNotFound('<h1>Page not found</h1>')
