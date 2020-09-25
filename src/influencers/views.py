from django.conf import settings
from django.shortcuts import render
from django.utils.translation import ugettext_lazy
from django.views import View
from django.http import HttpResponseNotFound

from elsawebsite.discount_plan import ORDER_DESCRIPTION
from elsawebsite.landing_views import BaseLandingView
from elsawebsite.promotion_views import ElsaProView
from elsawebsite.utils.website import get_country, set_lang, facebook_ids, set_language_on_ip
from influencers.models import Influencer
from elsawebsite.utils import ELSA_INFO, get_ip
import logging

logger = logging.getLogger(__name__)


class Rachel(ElsaProView):
    template = 'promo_campaigns/elsa-pro.html'
    prefix = 'INFRACHELEN'
    lang = ''
    prefix_map = {
        'VN': 'INFRACHELVI',
        'US': 'INFRACHELUS',
        'JP': 'INFRACHELJA',
        # 'IN': 'INFRACHELIN',
        # 'ID': 'INFRACHELID'
    }

    deal_name = "Rachel's English"
    extra_promotion = ugettext_lazy('Buy Lifetime and get 3-month voucher')

    def get(self, request):
        country = get_country(request)
        self.prefix = self.prefix_map.get(country, self.prefix)
        set_language_on_ip(request)
        top_sentence = ''
        if self.prefix == 'INFRACHELJA':
            self.template = 'pages/weblio_new_paypal.html'
            top_sentence = '生涯プランを購入すると、もう一つ3月間のライセンスが無料でついてきます！ご家族・ご友人にどうぞ'
        return render(request, self.template, {
            'top_sentence': top_sentence,
            'extra_promotion': self.extra_promotion,
            'deal_name': self.deal_name,
            'discount_code': self.prefix,
            'online_code': self.prefix,
            'lead_source': 'homepage',
            'special_bogo_display': 'none !important;',
            'facebook_ids': facebook_ids(),
            'country': country,
            'device': 'iPhone',
            'elsa_info': ELSA_INFO,
            'prices': self.get_prices(request),
            'order_description': ORDER_DESCRIPTION.get(request.LANGUAGE_CODE),
            'environ': settings.ENVIRON,
        })


class InfluencerView(BaseLandingView):
    influencers_by_country_templates = {
        'VI': 'pages/misslan_template.html',
        'JA': 'promo_campaigns/japan_template_newprice.html',
        'IN': 'promo_campaigns/india_template_ninety_percent_one_year.html',  # India
        'EN': 'promo_campaigns/english_template_newprice.html',  # Global
        'ID': 'promo_campaigns/indonesia_template.html'  # Indoneisa
    }

    def get(self, request, influencer_id):
        try:
            print(influencer_id)
            influencer = Influencer.objects.get(
                influencer_id=str(influencer_id), active=1
            )
            country = get_country(request)
            set_language_on_ip(request)
            self.prefix = influencer.discount_code
            if influencer.discount_code_map:
                self.prefix = influencer.discount_code_map.get(country, influencer.discount_code)
            template = influencer.template
            if influencer.template_map:
                template = influencer.template_map.get(country, influencer.template)
            extra_promotion = influencer.promotion
            if influencer.promotion_map:
                extra_promotion = influencer.promotion_map.get(country, influencer.promotion)
            if not template:
                # Old paypal method
                default_template = 'promo_campaigns/english_template_newprice.html'
                template = self.influencers_by_country_templates.get(
                    influencer.country, default_template)

            if self.prefix == "HANASLEXIS":
                discount = "20%"
            else:
                discount = "0%"

            context = {
                "name": influencer.influencer_name,
                "paypal_ID": influencer.paypal_id,
                "discount": discount,
                'elsa_info': ELSA_INFO,
                'prices': self.get_prices(request),
                'order_description': ORDER_DESCRIPTION.get(request.LANGUAGE_CODE),
                'environ': settings.ENVIRON,
                'extra_info': influencer.extra_info,
                # ----
                'extra_promotion': extra_promotion,
                'deal_name': influencer.influencer_name,
                'discount_code': self.prefix,
                'online_code': self.prefix,
                'lead_source': influencer.lead_source or '',
                'web_tracking_lead_source': self.prefix,
                'special_bogo_display': 'none !important;',
                'facebook_ids': facebook_ids(),
                'country': country,
            }

            return render(request, template, context)

        except Exception as e:
            logger.exception("Failed to retrieve influencer with id %s" % influencer_id)
            return HttpResponseNotFound('<h1>Page not found</h1>')

    def get_1(self, request, influencer_id):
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

            top_sentence = ''
            if influencer.discount_code == "INFKINYJA":
                top_sentence = " 生涯プランを購入すると、もう一つ1年間のライセンスが無料でついてきます！ご家族・ご友人にどうぞ！"

            context = {
                "name": influencer.influencer_name,
                "discount_code": influencer.discount_code,
                "paypal_ID": influencer.paypal_id,
                "discount": discount,
                'elsa_info': ELSA_INFO,
                'top_sentence': top_sentence,
                'prices': self.get_prices(request),
                'order_description': ORDER_DESCRIPTION.get(request.LANGUAGE_CODE),
                'environ': settings.ENVIRON,
                'extra_info': influencer.extra_info,
            }

            return render(request, template, context)

        except Exception as e:
            logger.exception("Failed to retrieve influencer with id %s" % influencer_id)
            return HttpResponseNotFound('<h1>Page not found</h1>')
