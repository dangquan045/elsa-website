import datetime
import json
import logging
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
from .utils.throttling import real_ip

from .utils import *
from .landing_views import BaseLandingView
reader = GeoIP2(settings.GEOIP_PATH)

logger = logging.getLogger('logdna')


class Youglish(View):
    def get(self, request):
        return render(request, 'pages/youglish.html')


class GoogleSearch(View):
    def get(self, request):
        return render(request, 'pages/googlec7e62fe3a5ce64c9.html')


class RegularPayment(View):
    def get(self, request):
        return render(request, 'pages/thankyou.html')


class About(View):
    def get(self, request):
        return render(request, 'pages/v2/about.html')


class Contact(View):
    def get(self, request):
        set_vi_language(request)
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


class GoogleVerify(View):
    def get(self, request):
        return render(request, 'pages/googlec54ae7914c848522.html')

# END STATIC PAGES


class Dashboard(View):
    def get(self, request):
        return render(request, 'pages/user-dash.html', {'GOOGLE_RECAPTCHA_SECRET_KEY': settings.GOOGLE_RECAPTCHA_SITE_KEY})

    def post(self, request):
        # Form Params
        email = request.POST.get('email')
        password = request.POST.get('password')
        request_type = request.POST.get('type')
        facebook_token = request.POST.get('facebook_token')
        server = request.POST.get('server')
        logger.debug("server: ", server)
        # get google captcha
        CAPTCHA_URL = settings.CAPTCHA_URL
        values = {
            'secret': settings.GOOGLE_RECAPTCHA_SECRET_KEY,
            'response': request.POST.get(u'g-recaptcha-response', None),
            'remoteip': request.META.get("REMOTE_ADDR", None),
        }
        captcha_response = requests.post(CAPTCHA_URL, params=values)
        result = json.loads(captcha_response.text)['success']

        # change urls and tokens if there's a server params in url
        if server == 'staging':
            LOGIN_URL = settings.STAGING_LOGIN_URL
            DOWNLOAD_DATA_URL = settings.STAGING_DOWNLOAD_DATA_URL
            TOKEN = settings.DEVELOPMENT_TOKEN
            DELETE_URL = settings.STAGING_DELETE_URL
        else:
            LOGIN_URL = settings.LOGIN_URL
            DOWNLOAD_DATA_URL = settings.DOWNLOAD_DATA_URL
            TOKEN = settings.PRODUCTION_TOKEN
            DELETE_URL = settings.DELETE_URL

        headers = {"x-access-token": TOKEN}
        # Check if it is a fb login
        if request_type == 'fb_login':
            body = {"facebook_token": facebook_token}
            response = requests.post(LOGIN_URL, headers=headers, json=body)
            if response.status_code == 200:
                session_token = json.loads(response.text)['session']
                return render(request, 'pages/dashboard.html', {"session_token": session_token, "email": 'facebook', "facebook_token": facebook_token, "server": server})
            else:
                error = 'Invalid email/password'
                return render(request, 'pages/user-dash.html', {'error': error})

        # handle download data request
        elif request_type == 'downloadData':
            session_token = request.POST.get('session-token')
            download_data_headers = {"x-access-token": TOKEN,  "x-session-token": session_token}
            response = requests.get(DOWNLOAD_DATA_URL + email, headers=download_data_headers)

            if response.status_code == 202:
                return render(request, 'pages/dashboard.html', {"success_msg": "A link to download your data has been sent to your email.", "display": "none"})
            else:
                return render(request, 'pages/user-dash.html', {"error": "An error has occured. Please log in and try again."})

        # handle delete request form. This elif allows using post as a faux delete request
        elif request_type == 'delete':
            session_token = request.POST.get('session-token')
            facebook_token = request.POST.get('facebook_token')
            # password = request.POST.get('password')
            # email = request.POST.get('email')
            # print ('delete email', email)
            delete_headers = {"x-access-token": TOKEN, "x-session-token": session_token}
            logger.debug("delete_headers", delete_headers)
            if(email == 'facebook'):
                body = {"type": "facebook", "facebook_token": facebook_token}
            else:
                body = {"email": email, "password": password}
            logger.debug("Delete Body: ", body)
            response = requests.delete(DELETE_URL, headers=delete_headers, json=body)
            logger.debug("Response from delete: ", response.text, response.status_code)
            success_msg = "Your account was successfully deleted. If you changed your mind, please sign up again."
            if(response.status_code == 200):
                return render(request, 'pages/login.html', {"error": success_msg})
            else:
                return render(request, 'pages/user-dash.html', {"error": "Your account was not deleted. Please try again."})

        # regular email and password flow
        else:
            # Make call to user server
            body = {"email": email, "password": password}
            response = requests.post(LOGIN_URL, headers=headers, json=body)
            if response.status_code == 200:
                session_token = json.loads(response.text)['session']
                # check if captcha is valid
                if result:
                    return render(request, 'pages/dashboard.html', {"session_token": session_token, "email": email, "password": password, "server": server})
                else:
                    return render(request, 'pages/user-dash.html', {"error": "Only humans allowed!", "server": server})
            else:
                return render(request, 'pages/user-dash.html', {"error": "Invalid email/password.", "server": server})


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
        set_vi_language(request)
        return render(request, 'pages/v2/index.html', {'elsa_info': ELSA_INFO})


class HomeRedirect(View):
    def get(self, request):
        set_vi_language(request)
        if request.LANGUAGE_CODE == 'vi':
            return redirect('/vi')
        if request.LANGUAGE_CODE == 'en':
            return redirect('/en')
        if request.LANGUAGE_CODE == 'ja':
            return redirect('/ja')


class Page404View(View):
    def get(self, request):
        set_vi_language(request)
        return render(request, 'pages/v2/404.html')


class Products(View):
    def get(self, request):
        set_vi_language(request)
        return render(request, 'pages/v2/product.html', {'elsa_info': ELSA_INFO})


class SuccessStories(View):
    def get(self, request):
        return HttpResponseNotFound(status=404)


class AboutUs(View):
    def get(self, request):
        return HttpResponseNotFound(status=404)


class InviteFriend(View):
    def get(self, request):
        set_vi_language(request)
        return render(request, 'pages/invite-friend.html', {'elsa_info': ELSA_INFO})


class RefundGuide(MarkdownView):
    markdown = markdown_template("refund.md")


class Faqs(View):
    def get(self, request):
        set_vi_language(request)
        if(request.LANGUAGE_CODE == 'vi'):
            template = 'pages/v2/faq_vi.html'
        elif(request.LANGUAGE_CODE == 'ja'):
            template = 'pages/v2/faq_ja.html'
        else:
            template = 'pages/v2/faq.html'
        return render(request, template, {'elsa_info': ELSA_INFO})


class Aboutv2(View):
    def get(self, request):
        set_vi_language(request)
        return render(request, 'pages/v2/about.html')


class Contactv2(View):
    def get(self, request):
        set_vi_language(request)
        return render(request, 'pages/v2/contact.html')


class Careersv2(View):
    def get(self, request):
        set_vi_language(request)
        request.session['link'] = "TEST"
        return render(request, 'pages/v2/careers.html')


class Careersv3(View):
    def get(self, request):
        set_vi_language(request)
        return render(request, 'pages/v3/careers.html')


class LandingPageB2BView(View):
    def get(self, request):
        set_vi_language(request)
        title = ''
        if (request.LANGUAGE_CODE == 'vi'):
            title = "ELSA 3-trong-1 - Giải pháp đào tạo tiếng Anh cho doanh nghiệp"
        else:
            title = "ELSA 3-in-1 - English learning solution for your business"
        return render(request, 'pages/b2b/index.html', {
            "title": title
        })


class ElsaInstantView(View):
    def get(self, request):
        return render(request, 'pages/elsa-instant/index.html')


class WordEventView(View):
    def get(self, request):
        return render(request, 'pages/word-event/index.html')
