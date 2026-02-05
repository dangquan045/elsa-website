import base64
import json
from typing import Any, Dict, Optional

from django.conf import settings
from django.core.paginator import Paginator, PageNotAnInteger, EmptyPage
from django.db import IntegrityError
from django.shortcuts import render
import requests
from django.views import View
from django.http import HttpResponseNotFound, HttpResponse, HttpResponseRedirect
import requests

from api.models_cache import HtmlCacheKeys
from configuration.data import get_elsa_info, configuration
from elsawebsite.discount_plan import ORDER_DESCRIPTION
from elsawebsite.landing_views import BaseLandingView
# from elsawebsite.utils.security import login_api, signup_api
from elsawebsite.utils.template_cache import elsa_cache
from elsawebsite.utils.website import get_country, set_lang, set_language_on_ip, get_browser_lang
from .models import PageConfig
from elsawebsite.utils import ELSA_INFO, s3
import logging
from django.utils import timezone
from datetime import datetime
import time
logger = logging.getLogger(__name__)


def to_date(s):
    x = timezone.datetime.fromisoformat(s)
    if settings.USE_TZ:
        return x.astimezone(timezone.utc)
    else:
        return x


# @elsa_cache
class GrowthLandingPage(BaseLandingView):
    http_method_names = ['get']
    lang_by_country = {
        'VN': 'vi',
        'JP': 'ja',
        'IN': 'ih',  # India
        # 'EN': 'en',  # Global
        'US': 'en',
        'ID': 'id',  # Indonesia
        'TH': 'th',
        # 'BR': 'br',
        'BR': 'pt',
        'ES': 'es',
    }
    template = 'promo_campaigns/growth/growth_global.html'

    PRO_PRODUCT_TYPES = [
        'elsa_pro',
        'elsa_speak',
        'bundle_elsa_pre_pro',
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
            logger.info('[UNIVERSAL_SIGNIN][CRM] Get user profile success')
            return resp_data
        except Exception as e:
            logger.error("[UNIVERSAL_SIGNIN][CRM] Get user profile failed by {e}")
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
            logger.info('[UNIVERSAL_SIGNIN][CRM] Get user entitlement success')
            return resp_data
        except Exception as e:
            logger.error("[UNIVERSAL_SIGNIN][CRM] Get user entitlement failed by {e}")
            return None


    @classmethod
    def _get_selected_package_product_type(cls, product_type, selected_package):
        if selected_package in product_type:
            return product_type.get(selected_package)

        if isinstance(selected_package, str) and 'premium' in selected_package:
            return 'premium'

        return None


    def get_language_code(self, request, country):
        lang = self.lang_by_country.get(country, request.LANGUAGE_CODE)
        if lang == 'pt-br':
            lang = 'br'
        return lang

    def get(self, request, url_id):
        try:
            config = PageConfig.objects.get(
                url_id=str(url_id)
            )
            if not config.active:
                raise ValueError('Inactive url!')
            today = timezone.now().date()
            if today < config.effective.date() or today > config.expire.date():
                return HttpResponseNotFound('<h1>Promotion ended or not started</h1>')
                # raise ValueError(f'Inactive url! {today}, {config.effective} {config.expire}')
            if config.info.get('countdown_end_date') and today >= datetime.strptime(config.info.get('countdown_end_date')[:10], '%m/%d/%Y').date():
                distance_status = 0
            else:
                distance_status = 1
            # print(f'[ip_country] {get_country(request)} [LANGUAGE_CODE] {request.LANGUAGE_CODE}')
            country = request.GET.get('_country_') or config.info.get('country') or get_country(request)
            user_language = request.GET.get('_lang_') or config.info.get('lang')
            try:
                if user_language:
                    set_lang(request, lang=user_language)
                else:
                    # user_language = set_language_on_ip(request)
                    user_language = get_browser_lang(request)
            except:
                logging.exception("set lang")
            # print(f'[country] {country} [user_language] {user_language}')
            template = self.template
            if config.info.get('template') is not None:
                if 'welcome' in config.info.get('template'):
                    template = 'promo_campaigns/growth/welcome_global.html'
                    if 'nova' in config.info.get('template'):
                        template = 'promo_campaigns/growth/tpl/nova_welcome_global.html'
                elif 'nova' in config.info.get('template'):
                    template = 'promo_campaigns/growth/tpl/seasonal_nova_global.html'
                elif 'premium-plus' in config.info.get('template'):
                    template = 'promo_campaigns/growth/tpl/presale_pre_plus.html'
                elif 'black-friday' in config.info.get('template'):
                    template = 'promo_campaigns/growth/tpl/black_friday.html'
                elif 'ietls' in config.info.get('template'):
                    template = 'promo_campaigns/growth/tpl/sa_ietls.html'
                elif 'us-promo' in config.info.get('template'):
                    template = 'promo_campaigns/growth/tpl/us_promo.html'

                if country.lower() == 'vn':
                    if config.info.get('use_vietnam_local_payment'):
                        template = 'promo_campaigns/growth/growth_vn.html'
                        if config.info.get('template') == 'welcome':
                            template = 'promo_campaigns/growth/welcome_vn.html'

            benefit_product_type = 'pro'
            catalog_json_paywall = {}
            try:
                if not catalog_json_paywall or len(catalog_json_paywall.get('catalogs', [])) == 0:
                    catalog_json_paywall = self.get_catalog_json_paywall(url_id, country, lang=user_language)
                # prices = self.get_prices_new(request, influencer_id)
                prices = self.get_prices_from_json_paywall(catalog_json_paywall, lang=user_language, country=country)
            except:
                ROTW = config.info.get('price_discount_code', {}).get('ROTW')  # rest of the world
                self.prefix = config.info.get('price_discount_code', {}).get(country, ROTW)
                if not self.prefix:
                    self.prefix = config.info.get('default_discount_code')
                if not self.prefix:
                    raise ValueError('Missing price setting!')
                prices = self.get_prices(request)

            discount_code = prices.get('discount_code') or self.prefix
            if not discount_code:
                raise ValueError('Missing price setting!')
            pricing_boxes_setting = config.info.get('pricing_boxes_setting', {})
            product_type = prices.get('product_type', {})
            if pricing_boxes_setting.get('free_trial'):
                if product_type.get(pricing_boxes_setting.get('free_trial').get('package')) == 'premium' \
                or product_type.get(pricing_boxes_setting.get('free_trial').get('package')) == 'nova_premium':
                    benefit_product_type = 'premium'
            else:
                for _membership in pricing_boxes_setting:
                    if product_type.get(_membership) == 'premium' or product_type.get(_membership) == 'nova_premium':
                        benefit_product_type = 'premium'
                        break

            if pricing_boxes_setting.get('lifetime_membership_combo_elsa_pro_ai_role_play_sa'):
                benefit_product_type = 'combo_lt_cb'

            auth_data = {}
            encoded_auth_data = request.COOKIES.get('auth_data', None)
            selected_package = request.GET.get('selected_package')
            logger.info(f"[UNIVERSAL_SIGNIN][CRM] {'found' if encoded_auth_data else 'not found'} encoded_auth_data")

            if encoded_auth_data:
                decoded_auth_data = self._decode_auth_data(encoded_auth_data)
                logger.info(f'[UNIVERSAL_SIGNIN][CRM] decode encoded_auth_data success')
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
                                # Show CRM page
                                pass
                            else:
                                # Show CRM page - showProLtOnlyModal();
                                is_redirect_to_profile_page = False
                        else:
                            if user_tier_code == 'pro' or user_tier_code == 'premium':
                                if config.info.get('upgrade_rule') == 'premium_only':
                                    selected_package_product_type = self._get_selected_package_product_type(product_type, selected_package)
                                    if selected_package_product_type in self.PRO_PRODUCT_TYPES:
                                        # Show CRM page
                                        is_redirect_to_profile_page = False
                                    if selected_package in self.PRO_PRODUCTS:
                                        is_redirect_to_profile_page = False

                                if is_redirect_to_profile_page:
                                    logger.info(f'[UNIVERSAL_SIGNIN][CRM] Redirect to /en/profile')
                                    return HttpResponseRedirect("/en/profile")

                    auth_data = {
                        'is_b2b_user': user_profile.get('is_b2b_user'),
                        'nova_mode': user_profile.get('nova_mode'),
                        'access_token': access_token,
                        'user_id': user_profile.get('external_id'),
                        'email': user_profile.get('email'),
                        'type': 'login'
                    }
                    logger.info(f'[UNIVERSAL_SIGNIN][CRM][AUTH_DATA] {auth_data}')
                    logger.info(f'[UNIVERSAL_SIGNIN][CRM] Redirect to {request.path}')
                else:
                    logger.error(f'[UNIVERSAL_SIGNIN][CRM] decode encoded_auth_data failed')

            exchange_price_value = 0
            exchange_price_data = {}
            if pricing_boxes_setting.get('lifetime_membership_premium', {}).get('discount_type', '') == 'exchange_price':
                _currency = prices.get('currency', 'usd')
                try:
                    response = requests.get(f'{settings.BE_HOST}/product-catalog/v1/exchange-prices/elsa_speak/lifetime?currency={_currency}')
                    response.raise_for_status()
                    exchange_price_data = response.json()
                    potential_value = exchange_price_data.get('exchange_price')
                    if isinstance(potential_value, (int, float)):
                        exchange_price_value = potential_value
                    else:
                        logger.warning(f"Invalid or missing 'exchange_price' in API response for currency {_currency}. Response: {exchange_price_data}")
                except requests.exceptions.RequestException as e:
                    logger.error(f"API call to fetch exchange price failed: {e}")
                except json.JSONDecodeError as e:
                    logger.error(f"Failed to decode JSON from exchange price API: {e}")
            context = {
                'elsa_info': get_elsa_info(),
                'prices': prices,
                'order_description': ORDER_DESCRIPTION.get(request.LANGUAGE_CODE),
                'environ': settings.ENVIRON,
                'info': config.info,
                'package_count': len(pricing_boxes_setting),
                'country': country,
                'lang': user_language,
                'LANGUAGE_CODE': user_language,
                'distance_status': distance_status,
                'content': config.info.get('content').get(user_language, {}),
                'discount_code': discount_code,
                'lead_source': config.info.get('lead_source', 'Growth'),
                'web_tracking_lead_source': config.info.get('lead_source', 'Growth'),
                'stripe_version': 'v3',
                'page_id': url_id,
                'benefit_product_type': benefit_product_type,
                'configuration_global': configuration(),
                'query_json': self.get_query_json(request),
                'auth_data': auth_data,
                'selected_package': request.GET.get("selected_package"),
                'exchange_price_value': exchange_price_value,
                'timestamp': int(time.time())
                # 'login_url': login_api(),
                # 'signup_url': signup_api(),
            }
            return render(request, template, context)
        except PageConfig.DoesNotExist:
            logging.warning("Failed to retrieve page with id %s" % url_id)
            return HttpResponseNotFound(render(request, 'promo_campaigns/404.html'))
        except Exception as e:
            logging.exception(f"Failed to retrieve page with id {url_id}.\n{str(e)}")
            if str(e) == 'Missing price setting!':
                return HttpResponseNotFound('<h1>Missing price setting!</h1>')
            return HttpResponseNotFound(render(request, 'promo_campaigns/404.html'))


class ConfigEdit(View):
    _models = PageConfig
    keys = ['url_id', 'active', 'effective', 'expire', 'info']
    _template = 'vn/edit_form_dlp_config.html'

    def get(self, request, _id):
        context = {
            'title': 'Edit landing page',
            'description': '',
            'keys': self.keys,
        }
        try:
            rows = self._models.objects.get(id=_id)
        except:
            return HttpResponseNotFound('<h1>Page not found</h1>')
        context['rows'] = rows
        context['domain'] = settings.DOMAIN
        return render(request, self._template, context)

    def post(self, request, _id):
        data = request.POST.dict()
        data['info'] = json.loads(data['info'])
        data['effective'] = to_date(data['effective'])
        data['expire'] = to_date(data['expire'])
        try:
            self._models.objects.update_or_create(defaults=data, id=_id)
            self.clear_cache(f"/ema/{data.get('url_id')}/")
        except IntegrityError as e:
            return HttpResponse(json.dumps({'error': str(e)}), content_type='application/json', status=200)
        return HttpResponse(json.dumps({'success': _id}), content_type='application/json', status=200)

    @staticmethod
    def clear_cache(path):
        # 1 path have many cache keys
        keys = HtmlCacheKeys.get_keys(path)
        for key in keys:
            try:
                s3.del_cache_key(key)
            except Exception as ee:
                logger.warning(f'del cache keys {ee}')


class ConfigDuplicate(ConfigEdit):
    def post(self, request, _id):
        data = request.POST.dict()
        data['info'] = json.loads(data['info'])
        data['effective'] = to_date(data['effective'])
        data['expire'] = to_date(data['expire'])
        try:
            p = self._models.objects.create(**data)
        except IntegrityError as e:
            return HttpResponse(json.dumps({'error': str(e)}), content_type='application/json', status=200)
        return HttpResponse(json.dumps({'success': p.id}), content_type='application/json', status=200)


class ConfigAdd(View):
    _models = PageConfig
    keys = ['url_id', 'active', 'effective', 'expire', 'info']
    _template = 'vn/edit_form_dlp_config.html'

    def get(self, request):
        context = {
            'title': 'Create landing page',
            'description': '',
            'keys': self.keys,
            "domain": settings.DOMAIN
        }
        return render(request, self._template, context)

    def post(self, request):
        data = request.POST.dict()
        data['info'] = json.loads(data['info'])
        data['effective'] = to_date(data['effective'])
        data['expire'] = to_date(data['expire'])
        try:
            p = self._models.objects.create(**data)
        except IntegrityError as e:
            return HttpResponse(json.dumps({'error': str(e)}), content_type='application/json', status=200)
        return HttpResponse(json.dumps({'success': p.id}), content_type='application/json', status=200)


class ConfigTool(View):
    _models = PageConfig
    keys = ['url_id', 'active', 'effective', 'expire', 'created']
    _template = 'vn/list_items.html'
    edit_url = 'edit/'
    add_url = 'new/'
    dup_url = 'dup/'

    def query(self):
        return self._models.objects.all()

    def process_paginator(self, rows, page, page_size):
        paginator = Paginator(rows, page_size)

        try:
            data = paginator.page(page)
        except PageNotAnInteger:
            data = paginator.page(1)
        except EmptyPage:
            data = paginator.page(paginator.num_pages)

        return data

    def get_rows(self, request):
        today = timezone.now().date()

        page = request.GET.get('page', 1)
        page_size = request.GET.get('page_size', 1000)

        rows = self.query().values('id', *self.keys).order_by('created')
        print(rows)
        if len(rows) == 0:
            return []

        data = self.process_paginator(rows, page, page_size)

        return data

    def get(self, request):
        context = {
            'title': 'Growth landing pages',
            'description': 'List of landing page configurations',
            'keys': self.keys,
            'keys_more': self.keys,
            'search_term': 'Seach url ...',
            'date_filter': 'no',
            'edit_url': self.edit_url,
            'add_url': self.add_url,
            'dup_url': self.dup_url,
            'domain': settings.DOMAIN
        }
        rows = self.get_rows(request)
        context['rows'] = rows
        print(context)
        return render(request, self._template, context)

    def post(self, request):
        context = {
            'title': 'Growth landing pages',
            'description': 'List of landing page configurations',
            'keys': self.keys,
            'keys_more': self.keys,
            'search_term': 'Seach url ...',
            'date_filter': 'no',
            'edit_url': self.edit_url,
            'add_url': self.add_url,
            'dup_url': self.dup_url,
        }
        query = request.POST.get('query', '')

        rows = self.query()

        rows = rows.filter(url_id=query)
        rows = rows.values(*self.keys).order_by('created')

        context['rows'] = self.process_paginator(rows, 1, 100)

        return render(request, self._template, context)

    @staticmethod
    def get_item(obj, field_name):
        try:
            return obj[field_name]
        except (TypeError, KeyError):
            return getattr(obj, field_name)
