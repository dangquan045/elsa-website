import os
import json
import requests
import mistune
from django.shortcuts import (redirect, render)
from django.http import (HttpResponse, HttpResponseRedirect, HttpResponseNotFound)
import logging
from django.conf import settings
from django.contrib.gis.geoip2 import GeoIP2
from django.utils import translation
from zohoelsa.models import Token, Leads

reader = GeoIP2(settings.GEOIP_PATH)
logger = logging.getLogger('logdna')


def get_device(request):
    user_agent = request.META.get('HTTP_USER_AGENT', '').lower()
    if "iphone" in user_agent.lower():
        return "iPhone"
    else:
        return "!iPhone"


def _getIP(request):
    try:
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0]
        else:
            ip = request.META.get('REMOTE_ADDR')
        if ip == '127.0.0.1':
            return 'VN'
        else:
            response = reader.country(ip)
            return response['country_code']
    except Exception as e:
        logger.exception("_getIP")
        return 'US'


def _getIPSum(request):
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0]
    else:
        try:
            ip = request.META.get('REMOTE_ADDR')
        except Exception as e:
            logger.debug("get remote_addr failed: ", e)
            return('US')
    ip_digits = ip.split('.')
    sum = 0
    for i in ip_digits:
        sum += int(i)
    return sum


def _set_vi_language(request):
    try:
        if request.session[translation.LANGUAGE_SESSION_KEY]:
            is_set_session_lang = True
    except Exception as e:
        is_set_session_lang = False
    user_language = request.LANGUAGE_CODE

    if not is_set_session_lang:
        country = _getIP(request)
        if country == 'VN':
            user_language = 'vi'
        elif country == 'JP':
            user_language = 'ja'
        else:
            user_language = 'en'
    translation.activate(user_language)
    request.session[translation.LANGUAGE_SESSION_KEY] = user_language


def _facebookIds():
    facebook_ids = [100008323924434, 100005908800395, 100004280800176,
                    100022093450858, 100020255105112, 100008096014534,
                    100004996901005, 100010559449021, 100006702398079,
                    100011655035871, 100014677876531, 100008961349328
                    ]
    return facebook_ids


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


def unsubscribe(request):
	if request.method == 'GET':
		return render(request, 'pages/unsubscribe.html')


def markdown_template(name):
	path = os.path.join(settings.TEMPLATE_PATH, name)
	logger.info("Markdown template at %s", path)
	with open(path) as f:
		return mistune.markdown(f.read())


def get_lead_by_lead_id(lead_id, token):
	url = "https://www.zohoapis.com/crm/v2/Leads/" + lead_id
	headers = {"Authorization": "Zoho-oauthtoken " + token}
	response = requests.get(url, headers=headers)
	return response.text


def get_deal_from_deal_zoho(record_id):
    token = get_token()
    url = "https://www.zohoapis.com/crm/v2/Deals/" + record_id
    headers = {"Authorization": "Zoho-oauthtoken " + token}
    try:
        response = requests.get(url, headers=headers)
    except Exception as e:
        logging.exception(e)
    try:
        deal_info = json.loads(response.text)['data'][0]
    except Exception as e:
        deal_info = False
    return deal_info


def get_info_from_contact_zoho(contact_id):
    token = get_token()
    url = "https://www.zohoapis.com/crm/v2/Contacts/" + contact_id + "?fields=Email,Phone,Full_Name"
    headers = {"Authorization": "Zoho-oauthtoken " + token}
    try:
        response = requests.get(url, headers=headers)
    except Exception as e:
        logging.exception(e)
    try:
        info = json.loads(response.text)['data'][0]
    except Exception as e:
        info = False
    return info


def refresh_token():
	CLIENT_ID = "1000.UPDDOD1KMBF0616706JNNYMXMTDGAX"
	CLIENT_SECRET = "8c942460d344ba841ce49c33bcd4fdeeb8f9b45037"
	REFRESH_TOKEN = "1000.93033e47b0c262fd067fd8fffc20a7af.35b88068027ab1e96e1e4f8b923191c0"
	URL = "https://accounts.zoho.com/oauth/v2/token?refresh_token=" + REFRESH_TOKEN + \
		"&client_id=" + CLIENT_ID + "&client_secret=" + CLIENT_SECRET + "&grant_type=refresh_token"
	response = requests.post(URL)
	logger.info('Hit refresh token: %s' % response.text)
	try:
		ACCESS_TOKEN = json.loads(response.text)["access_token"]
	except Exception as e:
		logger.error(e)
		ACCESS_TOKEN = "1000.b0c1fe68924ac0498a10855404b9f70d.d68425c5932f95d1745b8f939e01dc88"

	return ACCESS_TOKEN


def get_token():
	try:
		t = Token.objects.last()
		if t.is_expired():
			t.access_token = refresh_token()
			t.save()
	except Exception as e:
		t = Token(access_token=refresh_token())
		t.save()

	return t.access_token


def updateTempLeadId(record_id, headers, date):
	try:
		t = Token.objects.last()
		if t.is_expired():
			t.access_token = refresh_token()
			t.save()
		logger.info("Zoho Access Token: %s" % t)
	except Exception as e:
		t = Token(access_token=refresh_token())
		t.save()
		logger.error("Error getting token from db: %s. New token: %s" % (e, t))

	return t.access_token


class MappingURLWeb():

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