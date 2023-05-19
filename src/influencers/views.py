from django.conf import settings
from django.shortcuts import render, redirect
from django.http import HttpResponseNotFound

from configuration.data import get_elsa_info, configuration
from elsawebsite.discount_plan import ORDER_DESCRIPTION, ORDER_DESCRIPTION_SHORT
from elsawebsite.landing_views import BaseLandingView, VN_AFFILIATE_PAYMENT
from elsawebsite.utils.website import get_country, set_lang, facebook_ids, set_language_on_ip, CURRENCY_BY_LANG, \
    COUNTRY_LANGUAGE_MAP
from influencers.models import Influencer
import logging
from datetime import datetime
from dateutil.parser import parse
import pytz


class InfluencerView(BaseLandingView):
    influencers_by_country_templates = {
        'VN': 'pages/misslan_template.html',
        'VI': 'pages/misslan_template.html',
        'JA': 'promo_campaigns/japan_template_newprice.html',
        'JP': 'promo_campaigns/japan_template_newprice.html',
        'IN': 'promo_campaigns/india_template_ninety_percent_one_year.html',  # India
        'EN': 'promo_campaigns/english_template_newprice.html',  # Global
        'ID': 'promo_campaigns/indonesia_template.html'  # Indoneisa
    }
    lang_by_country = COUNTRY_LANGUAGE_MAP
    payment_url = VN_AFFILIATE_PAYMENT

    def get_language_code(self, request, country):
        lang = self.lang_by_country.get(country, request.LANGUAGE_CODE)
        if lang == 'pt-br':
            lang = 'br'
        return lang

    def get(self, request, influencer_id):
        try:
            influencer = Influencer.objects.get(
                influencer_id=str(influencer_id)
            )
            if not influencer.active:
                if influencer.inactive_redirect_link:
                    return redirect(
                        influencer.inactive_redirect_link, permanent=True
                    )
                return HttpResponseNotFound('<h1>Promotion stopped</h1>')
                # raise ValueError('Inactive influencer!')
            country = request.GET.get('_country_', get_country(request))
            if influencer.extra_info and influencer.extra_info.get('vn_price') == 'no':
                if country == 'VN':
                    country = 'EN'
            user_language = request.GET.get('_lang_')
            if user_language:
                try:
                    set_lang(request, lang=user_language)
                except:
                    pass
            elif influencer.extra_info and influencer.extra_info.get('lang'):
                user_language = influencer.extra_info.get('lang')
                if user_language == 'kr':
                    user_language = 'ko'
                set_lang(request, lang=user_language)
            else:
                # support_languages = []  # TODO: add to model or create a table link-lang_supported
                # if country in support_languages:  # some template are not ready for translation (<100% transalated)
                user_language = set_language_on_ip(request)
            logging.info(f'influencer_id {influencer_id} {user_language}')
            self.prefix = influencer.default_discount_code
            if influencer.discount_code_map:
                self.prefix = influencer.discount_code_map.get(country, self.prefix)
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
            if influencer.extra_info:
                memberships = influencer.extra_info.get('memberships', self.memberships)
                partner_logo = influencer.extra_info.get('partner_logo', '')
                campaign_text = influencer.extra_info.get('campaign_text', {}).get(user_language.lower(), {})

                countdown = influencer.extra_info.get('countdown', False)
                real_countdown = influencer.extra_info.get('real_countdown', '')
                after_countdown_discount_code = influencer.extra_info.get('after_countdown_discount_code', '')
                if countdown and real_countdown != '':
                    datetime_utc_now = datetime.utcnow().replace(tzinfo=pytz.utc)
                    datetime_real_countdown = parse(real_countdown.replace("GMT", ''))
                    is_expired = datetime_real_countdown < datetime_utc_now
                    # check if real_countdown expired today =>> apply after_countdown_discount_code
                    if is_expired and after_countdown_discount_code != '':
                        self.prefix = after_countdown_discount_code

                real_countdown_start = influencer.extra_info.get('real_cd_start', '')
                real_countdown_end = influencer.extra_info.get('real_cd_end', '')
                discount_code_after_real_cd = influencer.extra_info.get('discount_code_after_real_cd', '')
                if real_countdown and real_countdown_start != '' and real_countdown_end != '':
                    datetime_real_countdown_end = parse(real_countdown_end.replace("GMT", ''))
                    datetime_utc_now = datetime.utcnow().replace(tzinfo=pytz.utc)
                    is_expired = datetime_real_countdown_end < datetime_utc_now
                    if is_expired and discount_code_after_real_cd != '':
                        self.prefix = discount_code_after_real_cd
                
            else:
                memberships = self.memberships
                partner_logo = ''
                campaign_text = {}

            prices = self.get_prices(request)
            if (prices.get('currency') != 'vnd' and user_language == 'vi') or (template == 'promo_campaigns/influencer/new_influencer_template.html' and user_language not in ['es', 'pt', 'ja', 'id']):
                user_language = 'en'
                set_lang(request, lang=user_language)

            # TODO: validate memberships
            package_of_discount_code = []
            if 'discount_prices' in prices:
                package_of_discount_code = list(prices['discount_prices'].keys())
                if len(memberships) > 0:
                    for membership in memberships:
                        if membership not in package_of_discount_code:
                            memberships.remove(membership)

            print(f'user_language={user_language}')
            language_code = self.get_language_code(request, influencer.country)
            order_description = ORDER_DESCRIPTION.get(language_code)
            order_description_short = ORDER_DESCRIPTION_SHORT.get(language_code)
            if not order_description:
                order_description = ORDER_DESCRIPTION.get(user_language)
                order_description_short = ORDER_DESCRIPTION_SHORT.get(user_language)

            context = {
                "campaign_text": campaign_text,
                "name": influencer.influencer_name,
                "paypal_ID": influencer.paypal_id,
                "discount": discount,
                'elsa_info': get_elsa_info(),
                'configuration_global': configuration(),
                'prices': prices,
                'order_description': order_description,
                'order_description_short': order_description_short,
                'environ': settings.ENVIRON,
                'extra_info': influencer.extra_info,
                'banner_title': influencer.banner_title or '',
                'tracking_link': influencer.tracking_link or '',
                # ----
                'extra_promotion': extra_promotion,
                'deal_name': influencer.influencer_name,
                'discount_code': self.prefix,
                'online_code': self.prefix,
                'lead_source': influencer.lead_source or '',
                'web_tracking_lead_source': f"{influencer.lead_source}_{self.prefix}",
                'special_bogo_display': 'none !important;',
                'facebook_ids': facebook_ids(),
                'country': country,
                'LANGUAGE_CODE': language_code,
                'lang': language_code,
                'paypay_client_id': settings.PAYPAY_CLIENT_ID,
                'merchant_id': settings.MERCHANT_ID,
                # ----
                'currency': self.currency,
                'memberships': memberships,
                'membership': memberships[0] if len(memberships) > 0 else 'lifetime_membership',
                'payment_url': self.payment_url,
                'partner_logo': partner_logo,
                'package_of_discount_code': memberships if len(memberships) > 0 else package_of_discount_code,
            }
            logging.info(f'Influencer context {context}')
            return render(request, template, context)
        except Influencer.DoesNotExist:
            return HttpResponseNotFound('<h1>Page not found</h1>')
        except Exception as e:
            logging.info(f'Influencer Exception {e}')
            logging.exception("Failed to retrieve influencer with id %s" % influencer_id)
            return HttpResponseNotFound('<h1>Server Error</h1>')
