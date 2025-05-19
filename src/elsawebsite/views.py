import base64
import datetime
import json
import logging
import re
import uuid
from typing import Dict, Optional, Tuple
from urllib.parse import urlparse
import gspread
import os
import requests
from oauth2client.service_account import ServiceAccountCredentials
from django.conf import settings
from django.contrib.gis.geoip2 import GeoIP2
from django.core.mail import send_mail
from django.shortcuts import (redirect, render)
from django.views.generic import TemplateView
from django.views import View, defaults
from django.http import (HttpResponse, HttpResponseRedirect, HttpResponseNotFound)
from ratelimit.decorators import ratelimit

from configuration.data import get_elsa_info
from .utils.throttling import real_ip

from .utils import *
from .landing_views import BaseLandingView


reader = GeoIP2(settings.GEOIP_PATH)

logger = logging.getLogger(__name__)


class Youglish(View):
    def get(self, request):
        return render(request, 'pages/youglish.html')


class RegularPayment(View):
    def get(self, request):
        return render(request, 'pages/thankyou.html')


class About(View):
    def get(self, request):
        return render(request, 'pages/v2/about.html')


class Contact(View):
    def get(self, request):
        set_session_language(request)
        if (request.LANGUAGE_CODE == 'vi') and 'vi' in request.path:
            return render(request, 'pages/v2/contact.html')

        return render(request, 'pages/v2/contact.html')

    def post(self, request):
        to_email = 'support@elsanow.io'
        from_email = request.POST.get('email')
        name = request.POST.get('name')

        subject = 'Contact form submission from ' + name

        text_content = request.POST.get('message')

        send_mail(
            subject,
            text_content,
            from_email,
            [to_email, 'vien@elsanow.io'],
            fail_silently=False,
        )

        return render(request, 'pages/v2/contact.html', {'msg': 'Sent!'
                                                         })


class ContactVN(View):
    def get(self, request):
        return render(request, 'pages/contact-vn.html')

# END STATIC PAGES


class Test(View):
    def set_cookie(self, request, response):
        print(dict(request.GET))
        value = self.get_cookie(request)
        response.set_cookie('visits', value + 1)
        return response

    def get_cookie(self, request):
        if request.COOKIES.get('visits'):
            value = int(request.COOKIES.get('visits'))
            return value
        return 0

    def hung_test(self, request):
        response = render(request, 'test.html', {'visits': self.get_cookie(request) + 1})
        return self.set_cookie(request, response)

    def get(self, request):
        # return self.vien_test(request)
        return self.hung_test(request)

    def vien_test(self, request):
        # token = Payment.get_zoho_token()
        DIRNAME = os.path.dirname(__file__)
        scope = ['https://spreadsheets.google.com/feeds', 'https://www.googleapis.com/auth/drive']
        creds = ServiceAccountCredentials.from_json_keyfile_name(
            os.path.join(DIRNAME, 'client_secret.json'), scope)
        client = gspread.authorize(creds)
        # rev_tracking_sheet = client.open_by_key('1j0hSvPRHqLvdb76iyFigcCEMQGHyS_tK4GsCRoAN0Gw').get_worksheet(0)

        sheet = client.open_by_key('1wQ3S4MU0kQ_vNEYd451f6nPCUd4Y18KrVUjuBzjwBZQ').sheet1
        # month = sheet.cell(2, 6, value_render_option='FORMULA').value
        # for voucher in voucher_list:
        now = datetime.datetime.now()
        formatted_date = now.strftime("%Y-%m-%d")
        month = now.strftime("%m")
        # row = [membership, code, formatted_date, price, discount, month]
        row = ["testcodelifetime", "CLEVRSUN", formatted_date, "79.99", "20%", month, "PayPal"]
        sheet.insert_row(row, index=2, value_input_option="USER_ENTERED")
        # month = rev_tracking_sheet.cell(2, 5, value_render_option='FORMULA').value
        # gross_revenue = rev_tracking_sheet.cell(2, 9, value_render_option='FORMULA').value
        # row_2019 = ["lifetime_membership", "test_voucher_code_2", "vien@elsanow.io", formatted_date, month, "20%", "IELTS9", "79.99", gross_revenue]
        # rev_tracking_sheet.insert_row(row_2019, index=2, value_input_option="USER_ENTERED")
        # logger.debug("token: ", token)
        return HttpResponse("Vien is awesome")
        # country = get_ip(request)
        # if(country == 'VN'):
        # 	page_template = 'promo_campaigns/new_holiday_vn_template.html'
        # 	paypal_code = "V47VX83XVKDWN"
        # 	elif(country == 'JP'):
        # 		page_template = 'promo_campaigns/new_holiday_template.html'
        # else:
        # 	page_template = 'promo_campaigns/new_holiday_template.html'
        # return render(request, page_template, {
        # 	'deal_name': "Holiday Special",
        # 	'discount_code': "HolidaySpecialEN",
        # 	'paypal_code': "",
        # 	# 'paypal_code': "",
        # 	'facebook_ids': facebook_ids()
        # 	})
        # self.post_to_gsheet()
        # DIRNAME = os.path.dirname(__file__)
        # scope = ['https://spreadsheets.google.com/feeds','https://www.googleapis.com/auth/drive']
        # creds = ServiceAccountCredentials.from_json_keyfile_name(os.path.join(DIRNAME, 'client_secret.json'), scope)
        # client = gspread.authorize(creds)
        # #
        # rev_tracking_sheet = client.open_by_key('1ERYM7LsO5MvswOyThNQYtVcTxUXThWXOcQU19AIblaM').get_worksheet(0)
        # # worksheet_list = rev_tracking_sheet.worksheets()
        # # logger.debug("sheets: ", worksheet_list)
        # logger.debug("rev_tracking_sheet: ", rev_tracking_sheet)
        # #
        # month = rev_tracking_sheet.cell(2, 6, value_render_option='FORMULA').value
        # logger.debug("month: ", month)
        # # #
        # row = ["lifetime_memerbship", "testingcode", "vien@elsanow.io", "11/05/2018", "", month, "PayPal", "80%", "", "influencer", "internal campaign", 59.99]
        # rev_tracking_sheet.insert_row(row, index=2, value_input_option="USER_ENTERED")
        # # logger.debug("tracked", rev_tracking_sheet.insert_row(row, index=2, value_input_option="USER_ENTERED"))
        #
        # # logger.debug("sheet cell 2", rev_tracking_sheet.row(1))
        #
        # return render(request, 'promo_campaigns/special_jp_template.html')

    def post_to_gsheet(self):
        DIRNAME = os.path.dirname(__file__)
        scope = ['https://spreadsheets.google.com/feeds', 'https://www.googleapis.com/auth/drive']
        creds = ServiceAccountCredentials.from_json_keyfile_name(
            os.path.join(DIRNAME, 'client_secret.json'), scope)
        client = gspread.authorize(creds)
        # now = datetime.datetime.now()
        # formatted_date = now.strftime("%Y-%m-%d %H:%M")

        sheet = client.open_by_key('1b20UK8Az-8HrDvT1TXeozHLd-LlBjAAQnKtJZhJyDME').sheet1
        month = sheet.cell(2, 5, value_render_option='FORMULA').value
        discount = sheet.cell(2, 6, value_render_option='FORMULA').value
        usd = sheet.cell(2, 7, value_render_option='FORMULA').value
        note = ""
        rev_share = sheet.cell(2, 9, value_render_option='FORMULA').value

        row = ["lifetime_membership", "kinyuunikkiiNWYUI7", "nodachihiro@gmail.com",
               "2018-08-06 16:58", month, discount, usd, note, rev_share]
        # logger.debug("cell value", sheet.cell(2, 5, value_render_option='FORMULA').value)
        # logger.debug("type cell value", type(sheet.cell(2, 5, value_render_option='FORMULA').value))
        # logger.debug("sheet", sheet)
        sheet.insert_row(row, index=2, value_input_option="USER_ENTERED")


class MarkdownView(TemplateView):
    template_name = "markdown.html"
    markdown = None

    def get_context_data(self, **kwargs):
        context = super(MarkdownView, self).get_context_data(**kwargs)
        context["markdown"] = self.markdown
        return context


class PrivacyViView(MarkdownView):
    markdown = markdown_template("privacy_vi.md")


class PrivacyView(MarkdownView):
    markdown = markdown_template("privacy.md")


class TermsView(MarkdownView):
    markdown = markdown_template("terms.md")


class TermsViView(MarkdownView):
    markdown = markdown_template("terms_vi.md")


class Home(View):
    def get(self, request):
        set_session_language(request)
        return render(request, 'pages/v2/index.html', {'elsa_info': get_elsa_info()})


class HomeRedirect(View):
    def get(self, request):
        set_session_language(request)
        if request.LANGUAGE_CODE == 'vi':
            return redirect('/vi')
        if request.LANGUAGE_CODE == 'en':
            return redirect('/en')
        if request.LANGUAGE_CODE == 'ja':
            return redirect('/ja')


class Page404View(View):
    def get(self, request):
        set_session_language(request)
        return render(request, 'pages/v2/404.html')


class Products(View):
    def get(self, request):
        set_session_language(request)
        return render(request, 'pages/v2/product.html', {'elsa_info': get_elsa_info()})


class SuccessStories(View):
    def get(self, request):
        return HttpResponseNotFound(status=404)


class AboutUs(View):
    def get(self, request):
        return HttpResponseNotFound(status=404)


class InviteFriend(View):
    def get(self, request):
        set_session_language(request)
        return render(request, 'pages/invite-friend.html', {'elsa_info': get_elsa_info()})


class RefundGuide(MarkdownView):
    markdown = markdown_template("refund.md")


class Faqs(View):
    def get(self, request):
        set_session_language(request)
        if(request.LANGUAGE_CODE == 'vi'):
            template = 'pages/v2/faq_vi.html'
        elif(request.LANGUAGE_CODE == 'ja'):
            template = 'pages/v2/faq_ja.html'
        else:
            template = 'pages/v2/faq.html'
        return render(request, template, {'elsa_info': get_elsa_info()})


class Aboutv2(View):
    def get(self, request):
        set_session_language(request)
        return render(request, 'pages/v2/about.html')


class Contactv2(View):
    def get(self, request):
        set_session_language(request)
        return render(request, 'pages/v2/contact.html')


class Careersv2(View):
    def get(self, request):
        set_session_language(request)
        request.session['link'] = "TEST"
        return render(request, 'pages/v2/careers.html')


class Careersv3(View):
    def get(self, request):
        set_session_language(request)
        return render(request, 'pages/v3/careers.html')


class LandingPageB2BView(View):
    def get(self, request):
        set_session_language(request)
        title = ''
        if (request.LANGUAGE_CODE == 'vi'):
            title = "ELSA 3-trong-1 - Giải pháp đào tạo tiếng Anh cho doanh nghiệp"
        else:
            title = "ELSA 3-in-1 - English learning solution for your business"
        return render(request, 'pages/b2b/index.html', {
            "title": title
        })


class LPB2BThankYouView(View):
    def get(self, request):
        return render(request, 'pages/b2b/thankyou.html')


class ElsaInstantView(View):
    def get(self, request):
        return render(request, 'pages/elsa-instant/index.html')


class WordEventView(View):
    def get(self, request):
        return render(request, 'pages/word-event/index.html')


class UniversalSigninRedirectView(View):

    @classmethod
    def _unauthorized_redirect(cls, request):
        from_url = request.GET.get('from_url', '/')
        return HttpResponseRedirect(from_url)
    
    @classmethod
    def _decode_auth_data(cls, encoded_auth_data: str) -> Optional[Dict]:
        try:
            return json.loads(base64.b64decode(encoded_auth_data.replace('"', '')).decode("utf-8"))
        except:
            return None
        
    @classmethod
    def _get_user_profile(cls, access_token: str, request_id=None):
        try:
            resp = requests.get(
                f'{settings.BE_HOST}/user/api/v1/account',
                headers={
                    'x-session-token': access_token,
                    "Accept": "application/json"
                }
            )

            resp_data =  resp.json()
            logger.error(f'[UNIVERSAL_SIGNIN_CALLBACK][{request_id}] get user profile from user_server successfully')
            return resp_data
        except Exception as e:
            logger.error(f'[UNIVERSAL_SIGNIN_CALLBACK][{request_id}] get user profile from user_server failed by {e}')
    
    @classmethod
    def _get_user_entitlement(cls, access_token: str, request_id=None):
        try:
            resp = requests.get(
                f'{settings.BE_HOST}/entitlement/api/v1/user/entitlements?encrypt=false&purge_cache=false',
                headers={
                    'x-session-token': access_token,
                    "Accept": "application/json"
                }
            )

            resp_data = resp.json()
            logger.info(f'[UNIVERSAL_SIGNIN_CALLBACK][{request_id}] get user entitlement from entitilement_server successfully with status {resp.status_code}')
            return resp_data
        except Exception as e:
            logger.error(f'[UNIVERSAL_SIGNIN_CALLBACK][{request_id}] get user entitlement from entitilement_server failed by {e}')

        
    @classmethod
    def _get_product_template_data(cls, request, access_token, request_id):
        next_url = request.GET.get('from_url', '/')
        selected_package = request.GET.get('selected_package')
        discount_code = request.GET.get('discount_code', '')

        user_profile = cls._get_user_profile(access_token, request_id)
        
        
        user_entitlement = cls._get_user_entitlement(access_token, request_id)
        user_tier = user_entitlement.get('tier', {})
        user_tier_code = user_tier.get('code', 'free')
        user_tier_expire_at = user_tier.get('expire_at')

        data = {
            'is_b2b_user': user_profile.get('is_b2b_user'),
            'nova_mode': user_profile.get('nova_mode'),
            'access_token': access_token,
            'user_id': user_profile.get('external_id'),
            'email': user_profile.get('email'),
            'type': 'login'
        }

        logger.info(f'[UNIVERSAL_SIGNIN_CALLBACK][PRODUCT_TEMPLATE][{request_id}] template data - next_url {data}')
        
        if (
            selected_package == 'lifetime_membership_ai_role_play_sa' and not (
                user_tier_code == 'pro' and not user_tier_expire_at
            )
        ):
            logger.info(f'[UNIVERSAL_SIGNIN_CALLBACK][PRODUCT_TEMPLATE][{request_id}] lifetime_membership_ai_role_play_sa case - next_url {next_url}')
            return next_url, data
        
        if user_tier_code == 'free':
            next_url = f"/payment/stripe/checkout?discount_code={discount_code}&membership={selected_package}"
            logger.info(f'[UNIVERSAL_SIGNIN_CALLBACK][PRODUCT_TEMPLATE][{request_id}] free user case - next_url {next_url}')
            return next_url, data
        
        next_url = f"/en/profile"
        logger.info(f'[UNIVERSAL_SIGNIN_CALLBACK][PRODUCT_TEMPLATE][{request_id}] pro/premium case - next_url {next_url}')
        return next_url, data
        
    
    @classmethod
    def _get_template_data(cls, request, access_token, request_id) -> Optional[Tuple[str, Dict]]:
        template_data = None
        from_url = request.GET.get('from_url', '/')
        redirect_url = from_url

        from_url_obj = urlparse(from_url)

        if re.match(r"^/[a-zA-Z]{2}/product/?$", from_url_obj.path):
            redirect_url, template_data = cls._get_product_template_data(request, access_token, request_id)
            logger.info(f'[UNIVERSAL_SIGNIN_CALLBACK][{request_id}] handle template /en/product - next_url {redirect_url}')

        return redirect_url, template_data

    def get(self, request, *args, **kwargs):
        request_id = uuid.uuid4()
        encoded_auth_data = request.COOKIES.get('auth_data', None)

        if not encoded_auth_data:
            logger.info(f'[UNIVERSAL_SIGNIN_CALLBACK][{request_id}] encoded_auth_data notfound')
            return self._unauthorized_redirect(request)

        decoded_auth_data = self._decode_auth_data(encoded_auth_data)
        if not decoded_auth_data:
            logger.info(f'[UNIVERSAL_SIGNIN_CALLBACK][{request_id}] decoded_auth_data notfound')
            return self._unauthorized_redirect(request)
        
        access_token = decoded_auth_data.get('access_token')
        template_data = self._get_template_data(request, access_token, request_id)
        if not template_data:
            logger.info(f'[UNIVERSAL_SIGNIN_CALLBACK][{request_id}] template_data notfound')
            return self._unauthorized_redirect(request)
        
        redirect_url, data = template_data
        request.session['template_data'] = data

        logger.info(f'[UNIVERSAL_SIGNIN_CALLBACK][{request_id}] Redirected to {redirect_url}')
        return HttpResponseRedirect(redirect_url)
    