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
from django.views import View
from django.http import (HttpResponse, HttpResponseRedirect, HttpResponseNotFound)
from ratelimit.decorators import ratelimit

from .utils import *
from .landing_views import BaseLandingView
reader = GeoIP2(settings.GEOIP_PATH)

logger = logging.getLogger('logdna')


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


class LoginView(View):

    @ratelimit(key='ip', method='GET', rate=settings.DEFAULT_LIMIT_RATE, block=True)
    def get(self, request):
        country = get_ip(request)
        print('-=--get_ip', country)
        template_login = 'pages/login_vn.html' if country == 'VN' else 'pages/login.html'
        return render(request, template_login, {'GOOGLE_RECAPTCHA_SITE_KEY': settings.GOOGLE_RECAPTCHA_SITE_KEY})

    @ratelimit(key='ip', method='POST', rate=settings.DEFAULT_LIMIT_RATE, block=True)
    def post(self, request):
        # Form Params
        email = request.POST.get('email')
        password = request.POST.get('password')
        voucher = request.POST.get('voucher')
        request_type = request.POST.get('type')
        server = request.POST.get('server')
        facebook_token = request.POST.get('facebook_token')
        country = get_ip(request)
        template_login = 'pages/login_vn.html' if country == 'VN' else 'pages/login.html'
        template_redeem = 'pages/redeem_vn.html' if country == 'VN' else 'pages/redeem.html'

        user_ip = ""
        # logger.debug("x_forwarded_for", x_forwarded_for)
        try:
            x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
            if x_forwarded_for:
                user_ip = x_forwarded_for.split(',')[0]
            else:
                user_ip = request.META.get('REMOTE_ADDR')
            # logger.debug("ip: ", user_ip)
        except Exception as e:
            logger.debug("get forwarded ip failed: ", e)
        # get google captcha
        CAPTCHA_URL = settings.CAPTCHA_URL
        values = {
            'secret': settings.GOOGLE_RECAPTCHA_SECRET_KEY,
            'response': request.POST.get(u'g-recaptcha-response', None),
            'remoteip': request.META.get("REMOTE_ADDR", None),
        }
        captcha_response = requests.post(CAPTCHA_URL, params=values)
        result = json.loads(captcha_response.text)['success']
        # change urls and tokens there's a server params in url
        if server == 'staging':
            LOGIN_URL = settings.STAGING_LOGIN_URL
            BASE_VOUCHER_URL = settings.STAGING_VOUCHER_URL
            TOKEN = settings.DEVELOPMENT_TOKEN
        else:
            LOGIN_URL = settings.LOGIN_URL
            BASE_VOUCHER_URL = settings.VOUCHER_URL
            TOKEN = settings.PRODUCTION_TOKEN
        headers = {"x-access-token": TOKEN, "X-Forwarded-For": user_ip}

        # Check if it is a fb login
        if request_type == 'fb_login':
            body = {"facebook_token": facebook_token}
            response = requests.post(LOGIN_URL, headers=headers, json=body)
            if response.status_code == 200:
                session_token = json.loads(response.text)['session']
                # check if voucher exists in hidden field
                if voucher != "":
                    logger.debug("voucher is not null", voucher)
                    voucher_headers = {"x-access-token": TOKEN, "x-session-token": session_token}
                    VOUCHER_URL = BASE_VOUCHER_URL + voucher
                    # activate voucher with voucher in url
                    try:
                        response = requests.post(VOUCHER_URL, headers=voucher_headers)
                    except Exception as e:
                        error = 'Kích hoạt voucher xảy ra lỗi' if country == 'VN' else 'Redeem voucher fail'
                        logger.error('The exception when call API active voucher {}'.format(e))
                        return render(request, template_redeem, {'error': error, 'session_token': session_token})

                    return render(request, 'pages/results.html', {
                        'country': country
                    })
                # render redeem form after login
                return render(request, template_redeem, {"session_token": session_token, "server": server})
            else:
                if country == 'VN':
                    error = 'Không đúng email/mật khẩu đăng nhập'
                else:
                    error = 'Invalid email/password'
                return render(request, template_login, {'error': error})

        else:
            body = {"email": email, "password": password}
            try:
                response = requests.post(LOGIN_URL, headers=headers, json=body)
            except Exception as e:
                logger.error('The exception when call API authentication {}'.format(e))
                _msg = ''
                if country == 'VN':
                    _msg = 'Không đúng email hoặc mật khẩu đăng nhập'
                else:
                    _msg = 'Invalid email/password'
                return render(request, template_login, {'error': _msg})
            # Make call to user server
            if response.status_code == 200:
                if not result:
                    return render(request, template_login, {"error": "Only humans allowed!", "server": server})
                session_token = json.loads(response.text)['session']
                logger.debug("session_token: ", session_token)
                # check if voucher exists in hidden field
                if voucher != "":
                    logger.debug("voucher is not null", voucher)
                    voucher_headers = {"x-access-token": TOKEN, "x-session-token": session_token}
                    VOUCHER_URL = BASE_VOUCHER_URL + voucher
                    # activate voucher with voucher in url
                    try:
                        response = requests.post(VOUCHER_URL, headers=voucher_headers)
                    except Exception as e:
                        logger.error('The exception when call API active voucher {}'.format(e))
                        _msg = 'Không đúng email hoặc mật khẩu đăng nhập' if country == 'VN' else 'Invalid email/password'
                        return render(request, template_login, {'error': _msg})

                    return render(request, 'pages/results.html', {
                        'country': country
                    })
                # render redeem form after login
                return render(request, template_redeem, {"session_token": session_token, "server": server})

            else:
                logger.debug("error", response.status_code, response.text, body)
                if country == 'VN':
                    error = 'Không đúng email hoặc mật khẩu đăng nhập'
                else:
                    error = 'Invalid email/password'
                return render(request, template_login, {'error': error})


class RedeemVoucherView(View):

    @ratelimit(key='ip', method='GET', rate=settings.DEFAULT_LIMIT_RATE, block=True)
    def get(self, request):
        country = get_ip(request)
        if country == 'VN':
            return render(request, 'pages/login_vn.html')
        return render(request, 'pages/login.html')

    @ratelimit(key='ip', method='POST', rate=settings.DEFAULT_LIMIT_RATE, block=True)
    def post(self, request):

        logger.debug("Form params: %s", request.body)
        # Params to post to user server
        session_token = request.POST.get('session_token')
        server = request.POST.get('server')
        voucher = request.POST.get('voucher')
        user_ip = ""
        country = get_ip(request)
        context = {}
        template_redeem = 'pages/redeem_vn.html' if country == 'VN' else 'pages/redeem.html'
        # logger.debug("x_forwarded_for", x_forwarded_for)
        try:
            x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
            if x_forwarded_for:
                user_ip = x_forwarded_for.split(',')[0]
            else:
                user_ip = request.META.get('REMOTE_ADDR')
        except Exception as e:
            logger.debug("get forwarded ip failed: ", e)
        # Change token and url if server is staging
        if server == 'staging':
            TOKEN = settings.DEVELOPMENT_TOKEN
            VOUCHER_BASE_URL = settings.STAGING_VOUCHER_URL
        else:
            TOKEN = settings.PRODUCTION_TOKEN
            VOUCHER_BASE_URL = settings.VOUCHER_URL
        headers = {"x-access-token": TOKEN,
                   "x-session-token": session_token, "X-Forwarded-For": user_ip}
        VOUCHER_URL = VOUCHER_BASE_URL + voucher
        # logger.debug("***********", headers)
        # Make call to user server
        try:
            response = requests.post(VOUCHER_URL, headers=headers)
        except:
            logger.exception(f'Redeem Voucher with voucher: {voucher} fail to request voucher server')
            if country == 'VN':
                return render(request, template_redeem,
                              {'error': 'Xin lỗi, dịch vụ tạm thời gián đoạn, xin hãy quay lại sau!',
                               'session_token': session_token})
            else:
                return render(request, template_redeem,
                              {'error': 'Sorry, service is not available now, please comeback later!',
                               'session_token': session_token})
        logger.info(f'Redeem Voucher with voucher: {voucher} - reponse: {response.text}')
        logger.debug(response.status_code, response.text)
        if 200 <= response.status_code < 300:
            # if response.status_code == 202:
            return render(request, 'pages/results.html', {
                'country': country
            })
        # check if user already adds voucher to account
        elif response.status_code == 400:
            error = json.loads(response.text)['message']
            # customize message
            if 'depleted' in error:
                # error = 'Mã khoá học {} đã được kích hoạt và không thể sử dụng lại'.format(voucher) if country == 'VN' else "Voucher {} has been redeemed and cannot be used again".format(voucher)
                error = 'Mã kích hoạt {} không chính xác hoặc đã hết hạn'.format(
                        voucher) if country == 'VN' else "Invalid Code or expired {}".format(voucher)
            elif 'already' in error:
                if country == 'VN':
                    error = "Mã kích hoạt {} đã được sử dụng. Nếu bạn cần hỗ trợ, xin vui lòng liên hệ với, xin vui lòng liên hệ với support@elsanow.io".format(
                            voucher)
                else:
                    error = "Voucher {} has been redeemed. If you need support, please contact support@elsanow.io".format(
                            voucher)
            elif 'do not exist' in error:
                if country == 'VN':
                    error = "Mã kích hoạt {} không tồn tại.".format(
                        voucher
                    )
        
            return render(request, template_redeem, {'error': error, 'session_token': session_token})

        else:
            if country == 'VN':
                context = {'error': "Mã kích hoạt không chính xác", 'session_token': session_token}
            else:
                context = {'error': "Invalid Code", 'session_token': session_token}
            return render(request, template_redeem, context)


class SignUp(View):

    def post(self, request):
        # form params
        username = request.POST.get('username')
        email = request.POST.get('email')
        password = request.POST.get('password')
        finish_onboard = request.POST.get('finish_onboard').lower() == 'true'
        facebook_token = request.POST.get('facebook_token')
        request_type = request.POST.get('type')
        server = request.POST.get('server')
        user_ip = ""
        country = get_ip(request)
        template_login = 'pages/login_vn.html' if country == 'VN' else 'pages/login.html'
        template_redeem = 'pages/redeem_vn.html' if country == 'VN' else 'pages/redeem.html'
        # logger.debug("x_forwarded_for", x_forwarded_for)
        try:
            x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
            if x_forwarded_for:
                user_ip = x_forwarded_for.split(',')[0]
            else:
                user_ip = request.META.get('REMOTE_ADDR')
            # logger.debug("ip: ", user_ip)
        except Exception as e:
            logger.debug("get forwarded ip failed: ", e)
        # change urls and tokens there's a server params in url
        if server == 'staging':
            SIGNUP_URL = settings.STAGING_SIGNUP_URL
            TOKEN = settings.DEVELOPMENT_TOKEN
        else:
            SIGNUP_URL = settings.SIGNUP_URL
            TOKEN = settings.PRODUCTION_TOKEN
        headers = {"x-access-token": TOKEN, "X-Forwarded-For": user_ip}
        logger.debug("headers: ", headers)
        # check if it is a fb signup
        if request_type == "fb_signup":
            body = {"facebook_token": facebook_token, "finish_onboard": finish_onboard}
        else:
            body = {"email": email, "password": password,
                    "finish_onboard": finish_onboard, "username": username}
        # make call to user server
        try:
            response = requests.post(SIGNUP_URL, headers=headers, json=body)
        except Exception as e:
            _error = 'Đăng ký thất bại' if country == 'VN' else 'Sign up fail'
            return render(request, template_login, {"error": _error})

        if response.status_code == 201:
            # sign users in after they have successfully signed up
            logger.info("login requests body: {}".format(body))
            try:
                login_response = requests.post(settings.LOGIN_URL, headers=headers, json=body)
            except Exception as e:
                _error = 'Đăng nhập thất bại' if country == 'VN' else 'Login fail'
                return render(request, template_login, {"error": _error})

            logger.debug("login requests: ", login_response.text, login_response.status_code)
            # get session token to pass to voucher
            session_token = json.loads(login_response.text)['session']
            context = {}
            if country == 'VN':
                context = {"welcome_message": "Chào mừng đã đến với Elsa!",
                           "server": server, "session_token": session_token}
            else:
                context = {"welcome_message": "Welcome to Elsa!",
                           "server": server, "session_token": session_token}
            return render(request, template_redeem, context)
        elif response.status_code == 409:
            _error = 'Tài khoản email đã được sử dụng trước đây, vui lòng đăng nhập' if country == 'VN' else 'Email already exists. Please sign in.'
            return render(request, template_login, {"error": _error})

        else:
            _error = 'Vui lòng thử lại mà không có ký tự đặc biệt trong mật khẩu của bạn' if country == 'VN' else 'Please try again without special characters in your password'
            return render(request, template_login, {"error": _error})


def resetPassword(request):
    if request.method == 'GET':
        return redirect('login')

    if request.method == 'POST':
        email = request.POST.get('email')
        server = request.POST.get('pw-server')
        country = get_ip(request)
        template_login = 'pages/login_vn.html' if country == 'VN' else 'pages/login.html'
        if server == "staging":
            PASSWORD_RESET_URL = settings.STAGING_PASSWORD_RESET_URL + email
            TOKEN = settings.DEVELOPMENT_TOKEN
        else:
            PASSWORD_RESET_URL = settings.PASSWORD_RESET_URL + email
            TOKEN = settings.PRODUCTION_TOKEN
        headers = {"x-access-token": TOKEN}
        response = requests.get(PASSWORD_RESET_URL, headers=headers)
        logger.debug(response.status_code, response.text)
        # message = json.loads(response.text)['message'] + ""
        message = "Một liên kết đã được gửi tới {} để thay đổi mật khẩu của bạn. Vui lòng kiểm tra email của bạn và thư mục Spam".format(
            email) if country == 'VN' else "A link was sent to {} to change your password. Please check your email and the Spam folder.".format(email)
        if response.status_code == 200:
            return render(request, template_login, {"error": message})
        else:
            error = 'Địa chỉ email không chính xác' if country == 'VN' else 'Invalid Email Address'
            return render(request, template_login, {"error": error})


class ResetPassView(View):
    def get(self, request):
        hash = request.GET.get('h')
        if not hash:
            return redirect('login')
        return render(request, 'pages/reset-password.html', {"hash": hash})

    def post(self, request):
        hash = request.GET.get('h')
        server = request.GET.get('server')
        password = request.POST.get('password')

        LOGIN_URL = settings.PRODUCTION_URL + "/api/v1/password/reset"
        if server == 'staging':
            LOGIN_URL = settings.STAGING_URL + "/user/api/v1/password/reset"

        TOKEN = settings.PRODUCTION_TOKEN
        headers = {"x-access-token": TOKEN}
        data = {
            "hash": hash,
            "password": password
        }
        response = requests.post(LOGIN_URL, headers=headers, json=data)
        return HttpResponse(json.dumps({'status': response.status_code}), content_type='application/json', status=response.status_code)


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
