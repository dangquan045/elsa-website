import base64
import json
import time
from typing import Dict, Optional
from django.conf import settings
from django.shortcuts import render, redirect
from django.http import HttpResponseNotFound, HttpResponseRedirect
from django.utils import timezone
from django.utils.translation import check_for_language
import requests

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

    PRO_PRODUCT_TYPES = [
        'elsa_pro',
        'elsa_speak',
        'bundle_elsa_pre_pro'
    ]

    PRO_PRODUCTS = [
        'lifetime_membership',
        'one_month_credit',
        'one_year_credit',
        'six_months_credit',
        'three_months_credit',
        'two_years_credit',
        'lifetime_membership_bundle_elsa_pre_pro',
        'one_year_credit_bundle_elsa_pre_pro',
        'three_months_credit_bundle_elsa_pre_pro',
    ]


    @classmethod
    def _decode_auth_data(cls, encoded_auth_data: str) -> Optional[Dict]:
        try:
            return json.loads(base64.b64decode(encoded_auth_data.replace('"', '')).decode("utf-8"))
        except:
            return None

    @classmethod
    def _get_user_profile(cls, access_token: str):
        try:
            resp = requests.get(
                f'{settings.BE_HOST}/user/api/v1/account',
                headers={
                    'x-session-token': access_token,
                    "Accept": "application/json"
                }
            )

            resp_data = resp.json()
            logging.info('[UNIVERSAL_SIGNIN][INFLUENCER] Get user profile success')
            return resp_data
        except Exception as e:
            logging.error("[UNIVERSAL_SIGNIN][INFLUENCER] Get user profile failed by {e}")
            return None

    @classmethod
    def _get_user_entitlement(cls, access_token: str):
        try:
            resp = requests.get(
                f'{settings.BE_HOST}/entitlement/api/v1/user/entitlements?encrypt=false&purge_cache=false',
                headers={
                    'x-session-token': access_token,
                    "Accept": "application/json"
                }
            )

            resp_data = resp.json()
            logging.info('[UNIVERSAL_SIGNIN][INFLUENCER] Get user entitlement success')
            return resp_data
        except Exception as e:
            logging.error("[UNIVERSAL_SIGNIN][INFLUENCER] Get user entitlement failed by {e}")
            return None


    @classmethod
    def _get_selected_package_product_type(cls, product_type, selected_package):
        if selected_package in product_type:
            return product_type.get(selected_package)

        if isinstance(selected_package, str) and 'premium' in selected_package:
            return 'premium'

        return None

    def get(self, request, influencer_id):
        promo_code = request.GET.get('promocode', '')
        promo_code_templates = ['promo_campaigns/promo_code/promo_template.html', 'promo_campaigns/promo_code/promo_latam_template.html']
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
            template = influencer.template
            catalog_json_tracking = self.get_catalog_json_tracking(influencer_id)
            lead_source = catalog_json_tracking.get('LeadSource', None)
            if lead_source is None:
                lead_source = catalog_json_tracking.get('SiteCode')
            if template in ['promo_campaigns/influencer/new_influencer_bogosa_template.html', 'promo_campaigns/influencer/premium.html', 'promo_campaigns/influencer/new_influencer_template.html', 'promo_campaigns/influencer/new_influencer_template_checkout.html'] and catalog_json_tracking.get('SiteCode') not in ('welbox', 'relo-club', 'benefit-station'):
                nova_lp = configuration().get('release', {}).get('lp_nova_redirection', 'https://elsaspeak.com/inf/general-nova-lp/')
                return redirect(f'{nova_lp}?cache=no&lead_source={lead_source}&site_code={influencer_id}', permanent=True)

            if template in ['vn/new_index_to_discount_affiliate_vn.html']:
                return redirect('https://vn.elsaspeak.com', permanent=True)
            """
            if template in ['promo_campaigns/influencer/new_influencer_template_jp.html', 'pages/weblio_smart_button-new.html']:
                nova_jp_lp = configuration().get('release', {}).get('jp_lp_nova_redirection', 'https://elsaspeak.com/inf/general-nova-jp-lp/')
                return redirect(f'{nova_jp_lp}?cache=no&lead_source={lead_source}', permanent=True)
            """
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
            price_catalog = request.GET.get('_price_catalog_') or influencer.extra_info.get('price_catalog', True)
            catalog_json_paywall = {}
            available_langs = ''
            promo_code_check = {}
            prices_2nd = {}
            paywall_static_tpl = {}

            if template in ['promo_campaigns/influencer/premium.html', 'promo_campaigns/promo_code/promo_template.html', 'promo_campaigns/promo_code/promo_latam_template.html']:
                price_catalog = True
                translated_lang = ['en', 'ja', 'es']
                if user_language not in translated_lang:
                    user_language = 'en'
                    set_lang(request, lang=user_language)
                available_langs = ','.join(translated_lang)
            if promo_code and template in promo_code_templates:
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

            if check_for_language(user_language):
                print(f'user_language={user_language}')
            else:
                user_language = 'en'
                set_lang(request, lang=user_language)

            if template in ['promo_campaigns/influencer/inf_static_tpl_br.html']:
                paywall_static_tpl = self.get_package_config_from_paywall(catalog_json_paywall)

            if template in ['promo_campaigns/promo_code/promo_latam_template.html', 'promo_campaigns/influencer/inf_static_tpl_br.html'] and promo_code == '':
                promo_code = influencer.extra_info.get('promo_code', '')

            # TODO: validate memberships
            package_of_discount_code = []
            if 'discount_prices' in prices:
                package_of_discount_code = list(prices['discount_prices'].keys())
                if price_catalog or template in ['promo_campaigns/influencer/premium.html', 'promo_campaigns/promo_code/promo_template.html', 'promo_campaigns/promo_code/promo_latam_template.html']:
                    memberships = package_of_discount_code
                else:
                    if len(memberships) > 0:
                        for membership in memberships:
                            if membership not in package_of_discount_code:
                                memberships.remove(membership)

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


            universal_signin_integrated_templates = [
                'promo_campaigns/influencer/new_influencer_template_jp.html',
                'promo_campaigns/influencer/premium.html',
                'promo_campaigns/influencer/nova_premium.html',
                'promo_campaigns/promo_code/promo_template.html',
                'promo_campaigns/promo_code/promo_latam_template.html',
                'promo_campaigns/influencer/nova_influencer_template_jp.html',
                'pages/weblio_smart_button-new.html',
                'vn/new_index_to_discount_br-new.html',
                'vn/new_index_to_discount_affiliate-new.html',
                'promo_campaigns/influencer/new_influencer_template_v2.html'
            ]
            auth_data = {}
            if template in universal_signin_integrated_templates:
                encoded_auth_data = request.COOKIES.get('auth_data', None)
                selected_package = request.GET.get('selected_package')
                logging.info(f"[UNIVERSAL_SIGNIN][INFLUENCER] {'found' if encoded_auth_data else 'not found'} encoded_auth_data")

                if encoded_auth_data:
                    decoded_auth_data = self._decode_auth_data(encoded_auth_data)
                    logging.info(f'[UNIVERSAL_SIGNIN][INFLUENCER] decode encoded_auth_data success')
                    if decoded_auth_data:
                        access_token = decoded_auth_data.get('access_token')

                        user_profile = self._get_user_profile(access_token)
                        user_entitlement = self._get_user_entitlement(access_token)

                        user_tier = user_entitlement.get('tier', {})
                        user_tier_code = user_tier.get('code', 'free')
                        user_tier_expire_at = user_tier.get('expire_at')

                        if selected_package:
                            is_redirect_to_profile_page = True
                            if selected_package == 'lifetime_membership_ai_role_play_sa':
                                if user_tier_code == 'pro' and not user_tier_expire_at:
                                    # Show INF page
                                    pass
                                else:
                                    # Show INF page - showProLtOnlyModal();
                                    is_redirect_to_profile_page = False
                            else:
                                if user_tier_code == 'pro' or user_tier_code == 'premium':
                                    if is_redirect_to_profile_page:
                                        logging.info(f'[UNIVERSAL_SIGNIN][INFLUENCER] Redirect to /en/profile')
                                        return HttpResponseRedirect("/en/profile")

                        auth_data = {
                            'is_b2b_user': user_profile.get('is_b2b_user'),
                            'nova_mode': user_profile.get('nova_mode'),
                            'access_token': access_token,
                            'user_id': user_profile.get('external_id'),
                            'email': user_profile.get('email'),
                            'type': 'login'
                        }
                        logging.info(f'[UNIVERSAL_SIGNIN][INFLUENCER][AUTH_DATA] {auth_data}')
                        logging.info(f'[UNIVERSAL_SIGNIN][INFLUENCER] Redirect to {request.path}')
                    else:
                        logging.error(f'[UNIVERSAL_SIGNIN][INFLUENCER] decode encoded_auth_data failed')

            discount_code = prices.get('discount_code') or self.prefix
            context = {
                "campaign_text": campaign_text,
                "name": influencer.influencer_name,
                "paypal_ID": influencer.paypal_id,
                "discount": discount,
                'elsa_info': get_elsa_info(),
                'configuration_global': configuration(),
                'prices': prices,
                'prices_json': json.dumps(prices),
                'paywall_static_tpl': paywall_static_tpl,
                'prices_2nd': prices_2nd,
                'prefix_2nd': self.prefix_2nd,
                'order_description': order_description,
                'order_description_short': order_description_short,
                'environ': settings.ENVIRON,
                'extra_info': influencer.extra_info,
                'content': influencer.extra_info.get('content', {}).get(user_language, {}),
                'banner_title': influencer.banner_title or '',
                'tracking_link': influencer.tracking_link or '',
                # ----
                'extra_promotion': extra_promotion,
                'deal_name': influencer.influencer_name,
                'discount_code': discount_code,
                'online_code': discount_code,
                'lead_source': lead_source or influencer.lead_source or '',
                'web_tracking_lead_source': f"{influencer.lead_source}_{discount_code}",
                'special_bogo_display': 'none !important;',
                'facebook_ids': facebook_ids(),
                'country': country,
                'LANGUAGE_CODE': language_code,
                'lang': language_code,
                'paypay_client_id': settings.PAYPAL_CLIENT_ID,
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
                'template': template,
                'universal_signin_integrated_templates': universal_signin_integrated_templates,
                'auth_data': auth_data,
                'selected_package': request.GET.get("selected_package"),
                'timestamp': int(time.time())
                # 'login_url': login_api(),
                # 'signup_url': signup_api(),
            }
            # logging.info(f'Influencer context {context}')
            return render(request, template, context)
        except Influencer.DoesNotExist:
            return HttpResponseNotFound(render(request, 'promo_campaigns/404.html'))
        except Exception as e:
            logging.info(f'Influencer Exception {e}')
            logging.exception("Failed to retrieve influencer with id %s" % influencer_id)
            return HttpResponseNotFound(f'<h1>Server Error\n{str(e)}</h1>')

class JapanHomePageView(BaseLandingView):
    http_method_names = ['get']
    template = 'promo_campaigns/jp_homepage/homepage.html'
    influencer_id = 'japantwp'
    payment_url = VN_AFFILIATE_PAYMENT
    country = 'JP'
    user_language = 'ja'
    using_catalog = False

    def get(self, request):
        try:
            influencer = Influencer.objects.get(
                influencer_id=self.influencer_id
            )
            set_lang(request, lang=self.user_language)
            today = timezone.now().date()
            if today < influencer.effective.date() or today > influencer.expire.date() or not influencer.active:
                if influencer.inactive_redirect_link:
                    return redirect(
                        influencer.inactive_redirect_link, permanent=True
                    )
                return HttpResponseNotFound(render(request, 'promo_campaigns/404.html'))

            logging.info(f'influencer_id home {self.user_language}')
            self.prefix = influencer.default_discount_code
            if influencer.discount_code_map:
                self.prefix = influencer.discount_code_map.get(self.country, self.prefix)
            extra_promotion = influencer.promotion
            if influencer.promotion_map:
                extra_promotion = influencer.promotion_map.get(self.country, influencer.promotion)
            if influencer.extra_info:
                memberships = influencer.extra_info.get('memberships', self.memberships)
                partner_logo = influencer.extra_info.get('partner_logo', '')
                self.prefix_2nd = influencer.extra_info.get('discount_code_2nd', '')
                campaign_text = influencer.extra_info.get('campaign_text', {}).get(self.user_language.lower(), {})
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
                    catalog_json_paywall = self.get_catalog_json_paywall(self.influencer_id, self.country, lang=self.user_language)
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
            order_description = ORDER_DESCRIPTION.get(self.user_language)
            order_description_short = ORDER_DESCRIPTION_SHORT.get(self.user_language)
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
                'LANGUAGE_CODE': self.user_language,
                'lang': self.user_language,
                'paypay_client_id': settings.PAYPAL_CLIENT_ID,
                'merchant_id': settings.MERCHANT_ID,
                'domain': settings.DOMAIN,
                # ----
                'currency': self.currency,
                'memberships': memberships,
                'membership': memberships[0] if len(memberships) > 0 else 'lifetime_membership',
                'payment_url': self.payment_url,
                'partner_logo': partner_logo,
                'package_of_discount_code': memberships if len(memberships) > 0 else package_of_discount_code,
                'catalog_json_paywall': catalog_json_paywall,
                'available_langs': available_langs,
                'page_id': self.influencer_id,
                'promo_code_check': promo_code_check,
                'query_json': self.get_query_json(request),
                # 'login_url': login_api(),
                # 'signup_url': signup_api(),
            }
            # logging.info(f'Influencer context {context}')
            return render(request, self.template, context)
        except Influencer.DoesNotExist:
            return HttpResponseNotFound(render(request, 'promo_campaigns/404.html'))
        except Exception as e:
            logging.info(f'Influencer Exception {e}')
            logging.exception("Failed to retrieve influencer with id %s" % self.influencer_id)
            return HttpResponseNotFound('<h1>Server Error</h1>')





