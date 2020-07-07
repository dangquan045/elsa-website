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

from third_parties.hubspot import HubSpot
from third_parties.hubspot.exceptions import DuplicateDataError

reader = GeoIP2(settings.GEOIP_PATH)

logger = logging.getLogger('logdna')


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
    captcha = True
    captcha_context = {
        'GOOGLE_RECAPTCHA_SITE_KEY': settings.GOOGLE_RECAPTCHA_SITE_KEY,
        'captcha': captcha
    }
        
    def check_capcha(self, request):
        if self.captcha:
            user_ip = real_ip(request)
            CAPTCHA_URL = settings.CAPTCHA_URL
            values = {
                'secret': settings.GOOGLE_RECAPTCHA_SECRET_KEY,
                'response': request.POST.get(u'g-recaptcha-response', None),
                'remoteip': user_ip,
            }
            captcha_response = requests.post(CAPTCHA_URL, params=values)
            result = json.loads(captcha_response.text)['success']
            return result
        return True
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

    def post(self, request):
        request_data = request.body
        json_data = None
        try:
            json_data = json.loads(request_data)
        except json.JSONDecodeError as e:
            logger.error(str(e))
            return HttpResponse(status=400)

        if not json_data.get("email") or not json_data.get("name") or \
            not json_data.get("organization_name") or not json_data.get("phone_number"):
            json_resp = {
                "success": False,
                "error_code": "MISSING_IN_REQUEST",
                "msg": "Missing \"email\", \"name\", \"organization_name\", or \"phone_number\""
            }
            return HttpResponse(status=400, content=json.dumps(json_resp))

        if not self.check_capcha(request):
            json_resp = {
                "success": False,
                "error_code": "INVALID_CAPTCHA",
                "msg": "Invalid captcha"
            }
            return HttpResponse(status=400, content=json.dumps(json_resp))

        email = json_data["email"]
        name = json_data["name"]
        organization_name = json_data["organization_name"]
        phone_number = json_data["phone_number"]
        job_title = json_data["job_title"]
        note = json_data["note"]

        hubspot = HubSpot()
        try:
            hubspot.create_new_company_and_contact(
                company_name=organization_name,
                client_email=email,
                client_full_name=name,
                client_phone_number=phone_number,
                job_title=job_title,
                note=note,
            )
        except DuplicateDataError as e:
            json_resp = {
                "success": False,
                "error_code": "DUPLICATE_COMPANY",
                "msg": str(e)
            }
            return HttpResponse(status=400, content=json.dumps(json_resp))

        json_resp = {
            "success": True
        }
        return HttpResponse(status=200, content=json.dumps(json_resp))
class LPB2BThankYouView(View):
    def get(self, request):
        return render(request, 'pages/b2b/thankyou.html')

class ElsaInstantView(View):
    def get(self, request):
        return render(request, 'pages/elsa-instant/index.html')


class WordEventView(View):
    def get(self, request):
        return render(request, 'pages/word-event/index.html')
