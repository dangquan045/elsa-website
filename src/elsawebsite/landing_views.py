import json
import logging

import requests
from django.conf import settings
from django.http import HttpResponseNotFound
from django.shortcuts import render
from django.views import View

from configuration.data import get_elsa_info, configuration
from elsawebsite.utils import set_lang
from elsawebsite.discount_plan import DiscountFirst, ORDER_DESCRIPTION
from elsawebsite.utils.currency_format import currency_mapping
from elsawebsite.utils.province import get_vn_provinces
from elsawebsite.utils.payment_portal import get_payment_product
from elsawebsite.utils import s3
from elsawebsite.utils.security import login_api, signup_api
from elsawebsite.utils.website import CURRENCY_BY_LANG, get_country

logger = logging.getLogger(__name__)

DEFAULT_PAYMENT = '/payment/new-payment'
NON_COD_PAYMENT = '/payment/payment-noncod'
VN_AFFILIATE_PAYMENT = '/payment/new-payment-vn-aff'
# NO_ONLINE_PAYMENT = '/payment/new-payment-no-online'
NO_TRACKING_PAYMENT = '/payment/new-payment-discount'
DEFAULT_PREFIX = 'VNTEL'


def _format_number(num):
    if num % 1 == 0:
        return int(num)
    else:
        return num


PACKAGE_POSTFIX_MAP = {
    'premium': '_premium',
    'speech_analyzer_pro': '_sa'
}
DISCOUNT_CODE_ISSUE = ['PROSUBEN', 'PROSUBJA']


def _inject_payment_prices(discount_code, products):
    if discount_code in DISCOUNT_CODE_ISSUE:
        json_data = get_payment_product(discount_code, product_types='premium,elsa_pro')
    else:
        json_data = get_payment_product(discount_code)
    # print(f'json_payment_products {json_data}')
    if json_data['status_code'] == 200:
        product_dict = json.loads(json_data['content'])
        if 'product_type' not in products:
            products['product_type'] = {}
        if len(product_dict) > 0:
            for product in product_dict:
                if product['type'] == 'subscription':
                    # add new {'subscription': {}, 'trial_period_days': {}}
                    if 'subscription' not in products:
                        products['subscription'] = {}
                        products['trial_period_days'] = {}
                    # rewrite price
                    if product.get('extra', {}).get('source_package'):
                        package_name = product.get('extra', {}).get('source_package')
                    else:
                        if product['product_type'] != 'elsa_pro':
                            package_name = product['interval'] + '_credit' + PACKAGE_POSTFIX_MAP.get(product['product_type'], '')
                        else:
                            package_name = product['interval'] + '_credit'
                    if (package_name in products['base_prices']) and (currency_mapping(products['currency']) == product['currency'].upper()):
                        products['base_prices'][package_name] = _format_number(product['base_price'])
                        products['discount_percent'][package_name] = product['discount_percent']
                        products['discount_prices'][package_name] = _format_number(product['price'])
                        products['subscription'].update({package_name: product['id']})
                        products['trial_period_days'].update({package_name: product['trial_period_days']})
                        products['product_type'].update({package_name: product['product_type']})
                elif product['type'] == 'onetime':
                    if 'onetime' not in products:
                        products['onetime'] = {}
                    # rewrite price
                    if product.get('extra', {}).get('source_package'):
                        package_name = product.get('extra', {}).get('source_package')
                    else:
                        if product['interval'] == 'lifetime':
                            package_name = 'lifetime_membership' + PACKAGE_POSTFIX_MAP.get(
                                product['product_type'], '')
                        else:
                            package_name = product['interval'] + '_credit' + PACKAGE_POSTFIX_MAP.get(
                                product['product_type'], '')
                    if (package_name in products['base_prices']) and (currency_mapping(products['currency']) == product['currency'].upper()):
                        products['base_prices'][package_name] = _format_number(product['base_price'])
                        products['discount_percent'][package_name] = product['discount_percent']
                        products['discount_prices'][package_name] = _format_number(product['price'])
                        products['onetime'].update({
                            package_name: product['id']
                        })
                        products['product_type'].update({package_name: product['product_type']})
            # convert usd
            products = s3.update_usd_to_product_data(products)
    # print(f'inject_payment_prices {discount_code} {products}')
    return products


class BaseLandingView(View):
    http_method_names = ['get']
    # Base View that's using language to determine (currency, prefix)
    get_template = VN_AFFILIATE_PAYMENT
    lead_source = ''
    payment_url = DEFAULT_PAYMENT
    prefix = DEFAULT_PREFIX
    prefix_2nd = ''
    currency = 'usd'
    lang = ''  # no specific language
    url = ''
    extra_param = {}
    memberships = []

    def get_query_json(self, request):
        return request.GET.dict()

    def get_extra_param(self, request):
        return {}

    def get_basic_param(self, request):
        facebook_adset = request.GET.get('utm_medium', '')
        source = request.GET.get('utm_source', '')
        campaign = request.GET.get('utm_campaign', '')
        term = request.GET.get('utm_term', '')
        content = request.GET.get('utm_content', '')
        logger.info(f"User visit landing page {self.url} from adset: {facebook_adset} - "
                    f"source: {source} - campaign: {campaign} - term: {term} - content: {content}")
        return {
            "facebook_adset": facebook_adset,
            "source": source,
            "campaign": campaign,
            "content": content,
            "term": term,
            # -----------------------------
            'campaign_id': request.GET.get('campaign_id', ''),
            'adset_id': request.GET.get('adset_id', ''),
            'ad_id': request.GET.get('ads_id', ''),
        }

    def get_discount_code(self, request):
        discount_code = request.GET.get('discount_code')
        if discount_code:
            return discount_code
        return self.prefix

    def _get_default_currency(self, request):
        # return CURRENCY_BY_LANG.get(request.LANGUAGE_CODE, self.currency)
        return self.currency

    @staticmethod
    def get_catalog_json_paywall(page_id, country, lang='en'):
        url = f'{settings.BE_HOST}/product-catalog/v1/site/{page_id}/paywall?country={country.upper()}&language={lang}'

        res = requests.get(url)
        if res.status_code != 200:
            return {}
        return res.json()

    @staticmethod
    def get_catalog_json_tracking(page_id):
        url = f'{settings.BE_HOST}/product-catalog/v1/site/{page_id}/tracking'
        res = requests.get(url)
        if res.status_code != 200:
            return {}
        return res.json()

    @staticmethod
    def get_catalog_json_paywall_promo_code(page_id, country, promo_code='', lang='en'):
        url = f'{settings.BE_HOST}/product-catalog/v1/site/{page_id}/paywall?country={country.upper()}&language={lang}&promo_code={promo_code}'

        res = requests.get(url)
        if res.status_code != 200:
            return {}
        return res.json()

    def get_prices_from_json_paywall(self, catalog_json_paywall, lang='en', country='US'):
        def remove_trailing_zero(num):
            return int(num) if num.is_integer() else num

        prices = {
            "version": "catalog",
            "lang": lang,
            "title": "",
            "tagline": "",
            "country": country,
            "discount_code": "",
            "currency": "usd",
            "base_prices": {},
            "discount_percent": {},
            "first_cycle_percent": {},
            "discount_prices": {},
            "first_cycle_prices": {},
            "trial_period_days": {},
            "usd": {},
            "base_usd": {},
            "onetime": {},
            "subscription": {},
            "interface": {
                "onetime": {},
                "subscription": {},
            },
            "interface_all": {},
            "product_type": {},
            "interval": {
                "onetime": {},
                "subscription": {},
            },
            "extra": {
                "onetime": {},
                "subscription": {},
            },
            "product_type_count": {},
            "variant": {
                "onetime": {},
                "subscription": {},
            },
            "promo": {
                "onetime": {},
                "subscription": {},
                "code": {}
            },

        }

        catalogs = catalog_json_paywall.get('catalogs', [])
        prices['promo']['code'] = catalog_json_paywall.get('promo')
        prices['title'] = catalog_json_paywall.get('site', {}).get('title', '')
        prices['tagline'] = catalog_json_paywall.get('site', {}).get('tagline', '')
        for item in catalogs:
            variants = item.get('variants')
            if variants is not None:
                for v in variants:
                    source_package = v['extra']['source_package']
                    _type = v['type']
                    prices[_type][source_package] = v['id']
                    prices['interface'][_type][source_package] = v['interface']
                    prices['interface_all'][source_package] = v['interface']
                    prices['variant'][_type][source_package] = v
                    prices['promo'][_type][source_package] = {
                        'promotion_token': v.get('promotion_token', ''),
                        'is_promotion_applied': v.get('is_promotion_applied', False)
                    }
                    prices['product_type'][source_package] = v['product_type']
                    if v['product_type'] not in prices['product_type_count']:
                        prices['product_type_count'][v['product_type']] = 1
                    else:
                        prices['product_type_count'][v['product_type']] += 1
                    prices['interval'][_type][source_package] = v['interval']
                    prices['extra'][_type][source_package] = v['extra']
                    prices['currency'] = v['currency']
                    prices['base_prices'][source_package] = remove_trailing_zero(v['base_price'])
                    prices['discount_prices'][source_package] = remove_trailing_zero(v['price'])
                    prices['discount_percent'][source_package] = v['discount_percent']
                    prices['first_cycle_percent'][source_package] = v['first_cycle_percent']
                    prices['first_cycle_prices'][source_package] = remove_trailing_zero(v['first_cycle_price'])
                    prices['trial_period_days'][source_package] = v['trial_period_days']
                    prices['discount_code'] = v['code'].upper()
        # convert usd
        prices = s3.update_usd_to_product_data(prices)
        return prices

    def get_package_config_from_paywall(self, catalog_json_paywall):
        packages = {}
        packages['site'] = catalog_json_paywall.get('site')
        packages['packages'] = {}

        if 'catalogs' in catalog_json_paywall:
            catalogs = catalog_json_paywall['catalogs']
            if catalogs and 'variants' in catalogs[0] and catalogs[0]['variants']:
                packages['prefix'] = catalogs[0]['variants'][0]['code'].upper()

            catalog_dict = {}
            for catalog in catalogs:
                code = catalog.get('code')
                data = catalog.get('variants', [])
                catalog_dict[code] = {}

                for item in data:
                    membership = item['interface']['package']
                    tmp_package = {
                        'base_price': item.get('base_price'),
                        'discount_percent': item.get('discount_percent'),
                        'discount_price': item.get('price'),
                        'package_name': item['interface'].get('package_name'),
                        'button_text': item['interface'].get('button_text'),
                        'box_title': item['interface'].get('box_title'),
                        'is_featured': item['interface'].get('is_featured'),
                        'interface': item['interface'],
                        'currency': item['currency'],
                        'catalog': code,
                    }
                    catalog_dict[code][membership] = tmp_package

                packages['packages'] = catalog_dict
        return packages

    def get_prices(self, request, is_prefix_2nd=False):
        if is_prefix_2nd:
            discount_code = self.prefix_2nd
        else:
            discount_code = self.get_discount_code(request)
        discount_first = DiscountFirst.get_instance(discount_code)
        if not discount_first:
            currency = self._get_default_currency(request)
            discount_code = DiscountFirst.get_default_discount_code(currency)
            discount_first = DiscountFirst.get_instance(discount_code)
        # pick currency of the discount code
        self.currency = discount_first.currency
        return _inject_payment_prices(discount_code, discount_first.plan)

    def get_lead_source(self, request, *args, **kwargs):
        return request.GET.get('lead_source', self.lead_source)

    def _get_template(self, request):
        return self.get_template

    def _get_memberships(self, request):
        return self.memberships

    def get(self, request, *args, **kwargs):
        set_lang(request, self.lang)
        discount_code = self.get_discount_code(request)
        lead_source = self.get_lead_source(request, *args, **kwargs)
        prices = self.get_prices(request)
        currency = self.currency
        memberships = self._get_memberships(request)
        # return HttpResponseNotFound('<h1>Promotion stopped</h1>')
        return render(request,
                      self._get_template(request),
                      {
                          **self.get_basic_param(request),
                          **self.get_extra_param(request),
                          # -----------------------------
                          'environ': settings.ENVIRON,
                          'discount_code': discount_code,
                          'lead_source': lead_source,
                          'currency': currency,
                          'memberships': memberships,
                          'membership': memberships[0] if len(memberships) > 0 else 'lifetime_membership',
                          'payment_url': self.payment_url,
                          'elsa_info': get_elsa_info(),
                          'configuration_global': configuration(),
                          **self.extra_param,
                          'prices': prices,
                          'order_description': ORDER_DESCRIPTION.get(request.LANGUAGE_CODE),
                          'display_discount': {
                              'OL': {
                                  'can_apply': True,
                                  'code': '',
                                  'value': '',
                              }
                          },
                          'query_json': self.get_query_json(request),
                          # 'login_url': login_api(),
                          # 'signup_url': signup_api(),
                      })


class LandingPageByLanguage(BaseLandingView):
    # Base View that's using language to determine (currency, prefix)
    prefixes = {
        'vi': DEFAULT_PREFIX,
        'en': DEFAULT_PREFIX,
        'ja': DEFAULT_PREFIX,
        'id': DEFAULT_PREFIX,
        'hi': DEFAULT_PREFIX,
        'es': DEFAULT_PREFIX,
        'br': DEFAULT_PREFIX,
        'en-us': DEFAULT_PREFIX,
    }
    memberships = ("lifetime_membership", "one_year_credit", "six_months_credit", "three_months_credit")
    memberships_lang = {
        'vi': memberships,
        'en': memberships,
        'ja': memberships,
        'id': memberships,
        'hi': memberships,
        'es': memberships,
        'br': memberships,
        'en-us': memberships,
    }
    url = '/inf'
    extra_param = {
        "show_lang": False
    }

    currency = 'usd'
    lang = ''  # specific language to set
    currencies = CURRENCY_BY_LANG

    def get_discount_code(self, request):
        discount_code = request.GET.get('discount_code')
        if discount_code:
            return discount_code
        return self.prefixes.get(request.LANGUAGE_CODE, self.prefix)

    def _get_memberships(self, request):
        return self.memberships_lang.get(request.LANGUAGE_CODE, self.memberships)


class LandingPageByCountry(BaseLandingView):
    # Base View that's using country to determine (currency, prefix)
    prefixes = {
        'VN': DEFAULT_PREFIX,
        'US': DEFAULT_PREFIX,
    }
    memberships = ("lifetime_membership", "one_year_credit", "three_months_credit", "one_month_credit")
    memberships_country = {
        'VN': memberships,
        'US': memberships,
    }
    url = '/inf'
    extra_param = {
        "show_lang": False
    }

    currency = 'usd'
    lang = ''  # specific language to set

    def _get_memberships(self, request):
        country = request.GET.get('_country_', get_country(request))
        return self.memberships_country.get(country, self.memberships)

    def get_discount_code(self, request):
        discount_code = request.GET.get('discount_code')
        if discount_code:
            return discount_code
        country = request.GET.get('_country_', get_country(request))
        return self.prefixes.get(country, self.prefix)
