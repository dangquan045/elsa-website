import datetime
import os
import mistune
from django.shortcuts import (redirect, render)
from django.http import (HttpResponse, HttpResponseRedirect, HttpResponseNotFound)
import logging
from django.conf import settings
from django.contrib.gis.geoip2 import GeoIP2
from django.urls import LocalePrefixPattern
from geoip2.errors import AddressNotFoundError
from django.utils import translation

from elsawebsite.utils.throttling import real_ip

reader = GeoIP2(settings.GEOIP_PATH)
logger = logging.getLogger(__name__)

__all__ = ['MappingURLWeb', 'get_ip', 'get_ip_sum', 'set_session_language', 'facebook_ids', 'get_device', 'set_lang',
           'sitemap', 'sitemap_en', 'sitemap_ja', 'sitemap_vi', 'unsubscribe', 'markdown_template', 'ELSA_INFO', 'hide_lifetime',
           'set_language_on_ip', 'get_country', 'CURRENCY_BY_LANG']


# TODO: Bring this info to database, so we only need to update database to update website
ELSA_INFO = {
    'number_of_users': '7000000',
    'number_of_users_format': '7,000,000',
    'number_of_lessons': '1500',
    'number_of_lessons_format': '3,000',
    'rating_point': '4.5',
    'number_of_rating_users': '71k',
}
CURRENCY_BY_LANG = {
    'vi': 'vnd',
    'en': 'usd',
    'ja': 'jpy',
    'id': 'idr',
    'en-us': 'usd',
    'en-ca': 'cad',
    'es': 'mxn',
    'es-mx': 'mxn',
    'br': 'brl',
    'th': 'thb',
    'tw': 'twd',
    'hk': 'hkd',
    'fr': 'eur',
    'ph': 'php',
    'sg': 'sgd',
}
COUNTRY_LANGUAGE_MAP = {
    'VN': 'vi',
    'JP': 'ja',
    'IN': 'hi',
    'TH': 'th',
    'US': 'en',
    'ES': 'en',  # !
    'MX': 'es',  # !
    'ID': 'id',
    'AR': 'es',
    'BR': 'br',
    'PT': 'pt',
    'FR': 'fr',
    'PH': 'ph',
    'SG': 'sg',
    'LA': 'la',
    'MY': 'my',
}

AVAILABLE_LANGUAGE_MAP = {
    'vi': 'vi',
    'ja': 'ja',
    'hi': 'hi',
    'th': 'th',
    'en': 'en',
    'es': 'es',
    'id': 'id',
    'pt': 'pt',
    'pt-br': 'br',
    'br': 'br',
    'en-us': 'en',
    'en-ca': 'en',
    'fr': 'fr',
}


def get_time(fmt="%Y-%m-%d %H:%M:%S"):
    now = datetime.datetime.now()
    formatted_date = now.strftime(fmt)
    return formatted_date


def markdown_template(name):
    path = os.path.join(settings.TEMPLATE_PATH, name)
    logger.info("Markdown template at %s", path)
    with open(path) as f:
        return mistune.markdown(f.read())


def facebook_ids():
    _facebook_ids = [100008323924434, 100005908800395, 100004280800176,
                    100022093450858, 100020255105112, 100008096014534,
                    100004996901005, 100010559449021, 100006702398079,
                    100011655035871, 100014677876531, 100008961349328
                    ]
    return _facebook_ids


def unsubscribe(request):
    if request.method == 'GET':
        return render(request, 'pages/unsubscribe.html')


def get_device(request):
    user_agent = request.META.get('HTTP_USER_AGENT', '').lower()
    if "iphone" in user_agent.lower():
        return "iPhone"
    else:
        return "!iPhone"


def _get_ip_v0(request):
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    # logger.info(f'HTTP_X_FORWARDED_FOR {x_forwarded_for}')
    # logger.info(f'META {request.META}')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0]
    else:
        ip = request.META.get('REMOTE_ADDR')
    return ip


def _get_ip(request):
    return real_ip(request)


def get_country(request):
    try:
        if request.META.get('HTTP_CF_IPCOUNTRY'):
            return request.META.get('HTTP_CF_IPCOUNTRY')
        ip = _get_ip(request)
        if ip == '127.0.0.1':
            return 'VN'
        elif ip.startswith('172.31'):  # LBs or Heath checker
            return 'US'
        else:
            try:
                response = reader.country(ip)
                return response['country_code']
            except AddressNotFoundError:
                return ''
    except Exception as e:
        logger.exception("get_ip")
        return ''


def get_ip(request):
    try:
        if request.META.get('HTTP_CF_IPCOUNTRY'):
            return request.META.get('HTTP_CF_IPCOUNTRY')
        ip = _get_ip(request)
        if ip == '127.0.0.1':
            return 'VN'
        elif ip.startswith('172.31'):  # LBs or Heath checker
            return 'US'
        else:
            try:
                response = reader.country(ip)
                return response['country_code']
            except AddressNotFoundError:
                return 'US'
    except Exception as e:
        logger.exception("get_ip")
        return 'US'


def get_ip_sum(request):
    ip = _get_ip(request)
    ip_digits = ip.split('.')
    sum = 0
    for i in ip_digits:
        sum += int(i)
    return sum


def set_lang(request, lang=''):
    if not lang:
        request.LANGUAGE_CODE = set_session_language(request)
    else:
        translation.activate(lang)
        request.session[translation.LANGUAGE_SESSION_KEY] = lang
        request.LANGUAGE_CODE = lang
    return request.LANGUAGE_CODE


def set_session_language(request):
    pattern = LocalePrefixPattern()
    is_set_session_lang = False
    try:
        if request.session.get(translation.LANGUAGE_SESSION_KEY) or request.COOKIES.get(settings.LANGUAGE_COOKIE_NAME):
            is_set_session_lang = True
    except:
        pass
    if is_set_session_lang or pattern.match(request.resolver_match.route):
        user_language = request.LANGUAGE_CODE
        translation.activate(user_language)
        request.session[translation.LANGUAGE_SESSION_KEY] = user_language
        return user_language
    else:
        return set_language_on_ip(request)


def set_language_on_ip(request):
    country = get_ip(request)
    user_language = COUNTRY_LANGUAGE_MAP.get(country, 'en')
    translation.activate(user_language)
    request.session[translation.LANGUAGE_SESSION_KEY] = user_language
    return user_language


def get_browser_lang(request):
    _lang = request.LANGUAGE_CODE
    return AVAILABLE_LANGUAGE_MAP.get(_lang, 'en')


def sitemap(request):
    if request.method == 'GET':
        with open(os.path.join(settings.SITEMAP_PATH_DEFAUT, 'sitemap.xml')) as sitemap:
            return HttpResponse(sitemap.read(), content_type='text/xml')


def sitemap_vi(request):
    if request.method == 'GET':
        with open(os.path.join(settings.SITEMAP_PATH_DEFAUT, 'sitemap_vi.xml')) as sitemap_vi:
            return HttpResponse(sitemap_vi.read(), content_type='text/xml')


def sitemap_en(request):
    if request.method == 'GET':
        with open(os.path.join(settings.SITEMAP_PATH_DEFAUT, 'sitemap_en.xml')) as sitemap_en:
            return HttpResponse(sitemap_en.read(), content_type='text/xml')


def sitemap_ja(request):
    if request.method == 'GET':
        with open(os.path.join(settings.SITEMAP_PATH_DEFAUT, 'sitemap_ja.xml')) as sitemap_ja:
            return HttpResponse(sitemap_ja.read(), content_type='text/xml')


def hide_lifetime(country_code):
    '''
    Per PED-1937 https://elsacorp.atlassian.net/browse/PED-1937,
    hide lifetime package from 62 countries. 
    We load countries from ./excluded_lifetime_countries.py, 
    and check if country code exists
    '''
    from .excluded_lifetime_countries import countries
    
    return countries.get(str(country_code)) is not None


class MappingURLWeb:
    type_lang = ''
    path = ''

    def __init__(self, type_lang, path):
        self.type_lang = type_lang
        self.path = path

    def get_url_vi(self):
        url_new = ''
        if 'promembership' in self.path:
            url_new = 'dang-ky-elsa-pro'
        elif 'product-b2b' in self.path:
            url_new = 'san-pham-danh-cho-doanh-nghiep'
        elif 'about-us' in self.path:
            url_new = 've-elsa'
        elif 'introduce' in self.path:
            url_new = 'gioi-thieu'
        elif 'success-stories' in self.path:
            url_new = 'cau-chuyen-thanh-cong'
        elif 'faq' in self.path:
            url_new = 'cau-hoi-thuong-gap'
        elif 'career' in self.path:
            url_new = 'tuyen-dung'
        elif 'contact' in self.path:
            url_new = 'lien-he'
        elif 'product-learn-english-elsa-speak' in self.path:
            url_new = 'san-pham-hoc-tieng-anh-elsa-speak'
        else:
            url_new = ''
            return '/{}/{}'.format(self.type_lang, url_new)

        return '/{}/{}/'.format(self.type_lang, url_new)

    def get_url_en(self):
        url_new = ''
        if 'dang-ky-elsa-pro' in self.path:
            url_new = 'promembership'
        elif 'san-pham-danh-cho-doanh-nghiep' in self.path:
            url_new = 'product-b2b'
        elif 've-elsa' in self.path:
            url_new = 'about-us'
        elif 'gioi-thieu' in self.path:
            url_new = 'introduce'
        elif 'cau-chuyen-thanh-cong' in self.path:
            url_new = 'success-stories'
        elif 'cau-hoi-thuong-gap' in self.path:
            url_new = 'faq'
        elif 'tuyen-dung' in self.path:
            url_new = 'career'
        elif 'lien-he' in self.path:
            url_new = 'contact'
        elif 'san-pham-hoc-tieng-anh-elsa-speak' in self.path:
            url_new = 'product-learn-english-elsa-speak'
        else:
            url_new = ''
            return '/{}/{}'.format(self.type_lang, url_new)

        return '/{}/{}/'.format(self.type_lang, url_new)
