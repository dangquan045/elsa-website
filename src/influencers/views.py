import requests
from django.conf import settings
from django.shortcuts import render, redirect
from django.http import HttpResponseNotFound
from django.utils import timezone

from configuration.data import get_elsa_info, configuration
from elsawebsite.discount_plan import ORDER_DESCRIPTION, ORDER_DESCRIPTION_SHORT
from elsawebsite.landing_views import BaseLandingView, VN_AFFILIATE_PAYMENT
from elsawebsite.utils.template_cache import elsa_cache
from elsawebsite.utils.security import login_api, signup_api
from elsawebsite.utils.website import get_country, set_lang, facebook_ids, set_language_on_ip, CURRENCY_BY_LANG, \
    COUNTRY_LANGUAGE_MAP
from influencers.models import Influencer
import logging
from datetime import datetime
from dateutil.parser import parse
import pytz


# @elsa_cache
class InfluencerView(BaseLandingView):
    http_method_names = ['get']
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
    using_catalog = False
    INFINDO_REDIRECT = ('sacha', 'dave', 'zahid', 'syarif', 'desiurdianti', 'qania', 'dennis', 'gurukumrd', 'discoveryenglish', 'austina', 'diera', 'ryan', 'erika', 'satu', 'juannazhen', 'gritteagatha', 'eno', 'kezia', 'miracle', 'ezahazami', 'nailafarhana2', 'puriviera', 'keluargabahagia', 'samuelray', 'maryamqonita', 'junarasunyi', 'handokotjung', 'mfaizghifari', 'geraldvincentt', 'prajaelfikri', 'paramasuteja', 'genesiasynclaire', 'yunisetya', 'englishwithkaridho', 'eccyabla', 'akikolahitani', 'msdinda', 'niaghania', 'zhafira', 'englishfess_', 'ulinaci', 'ladybossproject.id', 'hrdbacot', 'bangjoe', 'andrianpermadi', 'peachyliv', 'rykaww', 'improveenglishcourse', 'ricaasrosa', 'rifamulyawan', 'aisharizqy', 'deramelia', 'haiirene', 'ilhamsaheri', 'monarizqa', 'missririn', 'ieltspresso', 'fachruqi', 'blendosboo', 'entafadila', 'sourvive', 'fathiafairuza', 'ELSAINSTAGRAMINDO', 'shanonjustin', 'pinkybilika', 'wiwifau', 'fadiahmukhsen', 'elisabetguwanto', 'chelseapotts', 'zulfazida', 'tipspedia', 'aaronsenglish', 'fahrudin', 'cariuangyok', 'indahshafira', 'cellinewijaya', 'englishvit', 'taeyangkulture', 'dinikopi', 'coachlika', 'yourjwaa', 'englishstudio', 'sellyshafira', 'arkademi', 'nadiaamalia', 'latifaskaa', 'randi', 'jerhemyowen', 'vicario', 'didit', 'asumsi', 'yot', 'sch', 'ntang', 'Renestudie', 'irwan', 'zelynafah', 'rio', 'lavina', 'eranitri', 'ELSATWITTERINDO', 'arpi', 'estherlubis', 'idaa', 'arum', 'akasa', 'wai', 'budiharjo', 'alfi', 'kinara', 'ardi', 'mestara', 'rivalni', 'Mujab', 'asti', 'ngomu', 'flo', 'deviyuliana', 'bangroy', 'taranggita', 'ryandwana', 'aqila', 'bp', 'namira', 'senja', 'fryadivams')

    def get_language_code(self, request, country):
        lang = self.lang_by_country.get(country, request.LANGUAGE_CODE)
        if lang == 'pt-br':
            lang = 'br'
        return lang

    # def get_prices_new(self, request, page_id, country=''):
    #     if not country:
    #         country = request.GET.get('_country_', get_country(request))
    #     catalog_json_paywall = self.get_catalog_json_paywall(page_id, country)
    #     return self.get_prices_from_json_paywall(catalog_json_paywall, lang=user_language, country=country)

    def get_catalog_info(self, influencer_id):
        return {}

    def _get_by_catalog(self, request, influencer_id):
        country = request.GET.get('_country_', get_country(request))
        user_language = request.GET.get('_lang_')
        if not user_language:
            user_language = COUNTRY_LANGUAGE_MAP.get(country, 'en')
        catalog_json_paywall = self.get_catalog_json_paywall(influencer_id, country, lang=user_language)

    def check_promo_code(self, promo_code):
        return False

    def get(self, request, influencer_id):
        promo_code = request.GET.get('promocode', '')
        try:
            influencer = Influencer.objects.get(
                influencer_id=str(influencer_id)
            )
            today = timezone.now().date()
            if today < influencer.effective.date() or today > influencer.expire.date() or not influencer.active:
                if influencer.inactive_redirect_link:
                    return redirect(
                        influencer.inactive_redirect_link, permanent=True
                    )
                return HttpResponseNotFound('<h1>Promotion stopped</h1>')
                # raise ValueError('Inactive influencer!')
            if influencer_id in self.INFINDO_REDIRECT:
                return redirect('https://id.elsaspeak.com/infindo23/', permanent=True)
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
                user_language = set_lang(request)
                # user_language = set_language_on_ip(request)
            logging.info(f'influencer_id {influencer_id} {user_language}')
            self.prefix = influencer.default_discount_code
            if influencer.discount_code_map:
                self.prefix = influencer.discount_code_map.get(country, self.prefix)
            template = influencer.template
            if influencer.template_map:
                template = influencer.template_map.get(country, influencer.template)
            # template = 'promo_campaigns/promo_code/promo_template.html'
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
            has_after_countdown_discount_code = False
            if influencer.extra_info:
                memberships = influencer.extra_info.get('memberships', self.memberships)
                partner_logo = influencer.extra_info.get('partner_logo', '')
                self.prefix_2nd = influencer.extra_info.get('discount_code_2nd', '')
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
                        has_after_countdown_discount_code = True

                real_countdown_start = influencer.extra_info.get('real_cd_start', '')
                real_countdown_end = influencer.extra_info.get('real_cd_end', '')
                discount_code_after_real_cd = influencer.extra_info.get('discount_code_after_real_cd', '')
                if real_countdown and real_countdown_start != '' and real_countdown_end != '':
                    datetime_real_countdown_end = parse(real_countdown_end.replace("GMT", ''))
                    datetime_utc_now = datetime.utcnow().replace(tzinfo=pytz.utc)
                    is_expired = datetime_real_countdown_end < datetime_utc_now
                    if is_expired and discount_code_after_real_cd != '':
                        self.prefix = discount_code_after_real_cd
                        has_after_countdown_discount_code = True
                
            else:
                memberships = self.memberships
                partner_logo = ''
                campaign_text = {}
            price_catalog = request.GET.get('_price_catalog_') or influencer.extra_info.get('price_catalog', False)
            catalog_json_paywall = {}
            available_langs = ''
            promo_code_check = {}
            prices_2nd = {}

            if template in ['promo_campaigns/influencer/premium.html', 'promo_campaigns/promo_code/promo_template.html']:
                price_catalog = True
                translated_lang = ['en', 'ja', 'es']
                if user_language not in translated_lang:
                    user_language = 'en'
                    set_lang(request, lang=user_language)
                available_langs = ','.join(translated_lang)
            if promo_code and template == 'promo_campaigns/promo_code/promo_template.html':
                catalog_json_paywall = self.get_catalog_json_paywall_promo_code(influencer_id, country, promo_code=promo_code, lang=user_language)
                if catalog_json_paywall and catalog_json_paywall.get('promo') and len(catalog_json_paywall.get('catalogs', [])) > 0:
                    promo_code_check = catalog_json_paywall.get('promo')
                    # TODO: check end_date and start_date
                    # if promo_code_check.end_date and promo_code_check.start_date
            if price_catalog:
                if not catalog_json_paywall or len(catalog_json_paywall.get('catalogs', [])) == 0:
                    catalog_json_paywall = self.get_catalog_json_paywall(influencer_id, country, lang=user_language)
                # prices = self.get_prices_new(request, influencer_id)
            if price_catalog and not has_after_countdown_discount_code:
                prices = self.get_prices_from_json_paywall(catalog_json_paywall, lang=user_language, country=country)
                self.currency = prices['currency']
                # _available_langs = catalog_json_paywall.get('site', {}).get('languages', [])
                # _available_langs = [l for l in _available_langs if l in translated_lang]
            else:
                prices = self.get_prices(request)
            if self.prefix_2nd != '':
                prices_2nd = self.get_prices(request, True)
            if (prices.get('currency') != 'vnd' and user_language == 'vi') or (template == 'promo_campaigns/influencer/new_influencer_template.html' and user_language not in ['es', 'pt', 'ja', 'id']):
                user_language = 'en'
                set_lang(request, lang=user_language)

            # TODO: validate memberships
            package_of_discount_code = []
            if 'discount_prices' in prices:
                package_of_discount_code = list(prices['discount_prices'].keys())
                if price_catalog or template in ['promo_campaigns/influencer/premium.html', 'promo_campaigns/promo_code/promo_template.html']:
                    memberships = package_of_discount_code
                else:
                    if len(memberships) > 0:
                        for membership in memberships:
                            if membership not in package_of_discount_code:
                                memberships.remove(membership)
            print(f'user_language={user_language}')
            order_description = {}
            order_description_short = {}
            language_code = user_language
            if influencer.country and influencer.country.upper() not in ('EN', 'ALL') and template != 'promo_campaigns/influencer/premium.html':
                language_code = self.get_language_code(request, influencer.country)
                order_description = ORDER_DESCRIPTION.get(language_code)
                order_description_short = ORDER_DESCRIPTION_SHORT.get(language_code)
            if not order_description:
                order_description = ORDER_DESCRIPTION.get(user_language)
                order_description_short = ORDER_DESCRIPTION_SHORT.get(user_language)

            discount_code = prices.get('discount_code') or self.prefix
            context = {
                "campaign_text": campaign_text,
                "name": influencer.influencer_name,
                "paypal_ID": influencer.paypal_id,
                "discount": discount,
                'elsa_info': get_elsa_info(),
                'configuration_global': configuration(),
                'prices': prices,
                'prices_2nd': prices_2nd,
                'prefix_2nd': self.prefix_2nd,
                'order_description': order_description,
                'order_description_short': order_description_short,
                'environ': settings.ENVIRON,
                'extra_info': influencer.extra_info,
                'banner_title': influencer.banner_title or '',
                'tracking_link': influencer.tracking_link or '',
                # ----
                'extra_promotion': extra_promotion,
                'deal_name': influencer.influencer_name,
                'discount_code': discount_code,
                'online_code': discount_code,
                'lead_source': influencer.lead_source or '',
                'web_tracking_lead_source': f"{influencer.lead_source}_{discount_code}",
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
                'catalog_json_paywall': catalog_json_paywall,
                'available_langs': available_langs,
                'page_id': influencer_id,
                'promo_code': promo_code,
                'promo_code_check': promo_code_check,
                'query_json': self.get_query_json(request),
                # 'login_url': login_api(),
                # 'signup_url': signup_api(),
            }
            # logging.info(f'Influencer context {context}')
            return render(request, template, context)
        except Influencer.DoesNotExist:
            return HttpResponseNotFound('<h1>Page not found</h1>')
        except Exception as e:
            logging.info(f'Influencer Exception {e}')
            logging.exception("Failed to retrieve influencer with id %s" % influencer_id)
            return HttpResponseNotFound('<h1>Server Error</h1>')

class JapanHomePageView(BaseLandingView):
    get_template = 'promo_campaigns/jp_homepage/homepage.html'
    influencer_id = 'japantwp'
    payment_url = VN_AFFILIATE_PAYMENT
    country = 'JP'
    user_language = 'ja'
    using_catalog = False

    def get_catalog_info(self, influencer_id):
        return {}

    def _get_by_catalog(self, request):
        catalog_json_paywall = self.get_catalog_json_paywall(self.influencer_id, self.country, lang=self.user_language)

    def check_promo_code(self, promo_code):
        return False

    def get(self, request):
        try:
            influencer = Influencer.objects.get(
                influencer_id=self.influencer_id
            )
            today = timezone.now().date()
            if today < influencer.effective.date() or today > influencer.expire.date() or not influencer.active:
                if influencer.inactive_redirect_link:
                    return redirect(
                        influencer.inactive_redirect_link, permanent=True
                    )
                return HttpResponseNotFound('<h1>Promotion stopped</h1>')
    
            logging.info(f'influencer_id {'home'} {self.user_language}')
            self.prefix = influencer.default_discount_code
            if influencer.discount_code_map:
                self.prefix = influencer.discount_code_map.get(self.country, self.prefix)
            template = self.get_template
            extra_promotion = influencer.promotion
            if influencer.promotion_map:
                extra_promotion = influencer.promotion_map.get(self.country, influencer.promotion)

            has_after_countdown_discount_code = False
            if influencer.extra_info:
                memberships = influencer.extra_info.get('memberships', self.memberships)
                partner_logo = influencer.extra_info.get('partner_logo', '')
                self.prefix_2nd = influencer.extra_info.get('discount_code_2nd', '')
                campaign_text = influencer.extra_info.get('campaign_text', {}).get(self.user_language.lower(), {})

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
                        has_after_countdown_discount_code = True

                real_countdown_start = influencer.extra_info.get('real_cd_start', '')
                real_countdown_end = influencer.extra_info.get('real_cd_end', '')
                discount_code_after_real_cd = influencer.extra_info.get('discount_code_after_real_cd', '')
                if real_countdown and real_countdown_start != '' and real_countdown_end != '':
                    datetime_real_countdown_end = parse(real_countdown_end.replace("GMT", ''))
                    datetime_utc_now = datetime.utcnow().replace(tzinfo=pytz.utc)
                    is_expired = datetime_real_countdown_end < datetime_utc_now
                    if is_expired and discount_code_after_real_cd != '':
                        self.prefix = discount_code_after_real_cd
                        has_after_countdown_discount_code = True
                
            else:
                memberships = self.memberships
                partner_logo = ''
                campaign_text = {}
            price_catalog = request.GET.get('_price_catalog_') or influencer.extra_info.get('price_catalog', False)
            catalog_json_paywall = {}
            available_langs = ''
            promo_code_check = {}
            prices_2nd = {}

            if price_catalog:
                if not catalog_json_paywall or len(catalog_json_paywall.get('catalogs', [])) == 0:
                    catalog_json_paywall = self.get_catalog_json_paywall('japantwp', self.country, lang=self.user_language)
                # prices = self.get_prices_new(request, influencer_id)
            if price_catalog and not has_after_countdown_discount_code:
                prices = self.get_prices_from_json_paywall(catalog_json_paywall, lang=self.user_language, country=self.country)
                self.currency = prices['currency']
                # _available_langs = catalog_json_paywall.get('site', {}).get('languages', [])
                # _available_langs = [l for l in _available_langs if l in translated_lang]
            else:
                prices = self.get_prices(request)
            if self.prefix_2nd != '':
                prices_2nd = self.get_prices(request, True)

            # TODO: validate memberships
            package_of_discount_code = []
            if 'discount_prices' in prices:
                package_of_discount_code = list(prices['discount_prices'].keys())
                if price_catalog:
                    memberships = package_of_discount_code
                else:
                    if len(memberships) > 0:
                        for membership in memberships:
                            if membership not in package_of_discount_code:
                                memberships.remove(membership)
            print(f'user_language={self.user_language}')
            order_description = {}
            order_description_short = {}
            language_code = 'ja'
            order_description = ORDER_DESCRIPTION.get(language_code)
            order_description_short = ORDER_DESCRIPTION_SHORT.get(language_code)
            discount_code = prices.get('discount_code') or self.prefix
            context = {
                "campaign_text": campaign_text,
                "name": influencer.influencer_name,
                "paypal_ID": influencer.paypal_id,
                'elsa_info': get_elsa_info(),
                'configuration_global': configuration(),
                'prices': prices,
                'prices_2nd': prices_2nd,
                'prefix_2nd': self.prefix_2nd,
                'order_description': order_description,
                'order_description_short': order_description_short,
                'environ': settings.ENVIRON,
                'extra_info': influencer.extra_info,
                'banner_title': influencer.banner_title or '',
                'tracking_link': influencer.tracking_link or '',
                # ----
                'extra_promotion': extra_promotion,
                'deal_name': influencer.influencer_name,
                'discount_code': discount_code,
                'online_code': discount_code,
                'lead_source': influencer.lead_source or '',
                'web_tracking_lead_source': f"{influencer.lead_source}_{discount_code}",
                'special_bogo_display': 'none !important;',
                'facebook_ids': facebook_ids(),
                'country': self.country,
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
                'catalog_json_paywall': catalog_json_paywall,
                'available_langs': available_langs,
                'page_id': 'japantwp',
                'promo_code_check': promo_code_check,
                'query_json': self.get_query_json(request),
                # 'login_url': login_api(),
                # 'signup_url': signup_api(),
            }
            # logging.info(f'Influencer context {context}')
            return render(request, template, context)
        except Influencer.DoesNotExist:
            return HttpResponseNotFound('<h1>Page not found</h1>')
        except Exception as e:
            logging.info(f'Influencer Exception {e}')
            logging.exception("Failed to retrieve influencer with id %s" % 'japantwp')
            return HttpResponseNotFound('<h1>Server Error</h1>')

        

 

