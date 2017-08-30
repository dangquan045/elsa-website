import os
import json
import requests
import mistune
from django.views.generic import TemplateView
from django.views import View
from django.shortcuts import render
from django.conf import settings
import logging

class OpenM(View):
    def get(self, requests):
        return render(requests, 'pages/openm.html')
        
class SSP(View):
    def get(self, requests):
        return render(requests, 'pages/speech-scientist.html')

class VP(View):
    def get(self, requests):
        return render(requests, 'pages/vp-engineer.html')

class SeniorIOS(View):
    def get(self, requests):
        return render(requests, 'pages/senior-ios.html')

class TrangDang(View):
    def get(self, requests):
        return render(requests, 'pages/trangdang.html')

class NhiTran(View):
    def get(self, requests):
        return render(requests, 'pages/nhitran.html')

class HienHo(View):
    def get(self, requests):
        return render(requests, 'pages/hienho.html')

class ThanhLam(View):
    def get(self, requests):
        return render(requests, 'pages/thanhlam.html')

class MyNguyen(View):
    def get(self, requests):
        return render(requests, 'pages/mynguyen.html')

class ChiNguyen(View):
    def get(self, requests):
        return render(requests, 'pages/chinguyen.html')

class HaoTruong(View):
    def get(self, requests):
        return render(requests, 'pages/haotruong.html')

class CongBui(View):
    def get(self, requests):
        return render(requests, 'pages/congbui.html')

class Willielts(View):
    def get(self, requests):
        return render(requests, 'pages/willielts.html')

class Aesla(View):
    def get(self, request):
        return render(request, 'pages/aesla.html')

class KevinKien(View):
    def get(self, request):
        return render(request, 'pages/kevinkien.html')

class MSLiveStream(View):
    def get(self, request):
        return render(request, 'pages/livestream.html')

class FullStack(View):
    def get(self, request):
        return render(request, 'pages/fullstack.html')

class YolaCamp(View):
    def get(self,request):
        return render(request, 'pages/yola.html')

class Vacc(View):
    def get(self,request):
        return render(request, 'pages/vacc.html')

class AmericanAccentCourse(View):
    def get(self, request):
        return render(request, 'pages/AmericanAccentCourse.html')

class EnglishFluently(View):
    def get(self, request):
        return render(request, 'pages/speakEnglishFluently.html')

class GoogleSearch(View):
    def get(self, request):
        return render(request, 'pages/googlec7e62fe3a5ce64c9.html')

class BanCuaHa(View):
    def get(self, request):
        return render(request, 'pages/bancuaha.html')

class VnStartUp(View):
    def get(self, request):
        return render(request, 'pages/vn-startup.html')

class NoiChuan(View):
    def get(self, request):
        return render(request, 'pages/noiChuan.html')

class ElsaVN(View):
    def get(self, request):
        return render(request, 'pages/vn-index.html')

class Cindy(View):
    def get(self, request):
        return render(request, 'pages/cindy.html')

class TuVung(View):
    def get(self, request):
        return render(request, 'pages/tuvung.html')

class SieuToc(View):
    def get(self, request):
        return render(request, 'pages/sieutoc.html')

class UCAN(View):
    def get(self ,request):
        return render(request, 'pages/ucan.html')

class MissLan(View):
    def get(self ,request):
        return render(request, 'pages/misslan.html')

class IELTS(View):
    def get(self ,request):
        return render(request, 'pages/IELTS.html')

class KennyN(View):
    def get(self ,request):
        return render(request, 'pages/KennyN.html')

class MoonESL(View):
    def get(self, request):
        return render(request, 'pages/moonESL.html')

class TriangleEnglish(View):
    def get(self, request):
        return render(request, 'pages/triangleEnglish.html')

class FptDay(View):
    def get(self, request):
        return render(request, 'pages/fptday.html')

class BacDuong(View):
    def get(self, request):
        return render(request, 'pages/BacDuong.html')

class DiscountWeek(View):
    def get(self, request):
        return render(request, 'pages/discountweek.html')

class VanTran(View):
    def get(self, request):
        return render(request, 'pages/vantran.html')

class Youglish(View):
    def get(self, request):
        return render(request, 'pages/youglish.html')

class Student(View):
    def get(self, request):
        return render(request, 'pages/payment.html')

class Discount(View):
    def get(self, request):
        return render(request, 'pages/discount.html')

class LifetimeDiscount(View):
    def get(self, request):
        return render(request, 'pages/lifetimediscount.html')

class HoaVan(View):
    def get(self, request):
        return render(request, 'pages/hoavandiscount.html')

class ThaiDinh(View):
    def get(self, request):
        return render(request, 'pages/thaidinh.html')

class DanHauer(View):
    def get(self, request):
        return render(request, 'pages/danHauer.html')

class CoQuynh(View):
    def get(self, request):
        return render(request, 'pages/coquynh.html')

class Huongmysheo(View):
    def get(self, request):
        return render(request, 'pages/huongmysheo.html')

class HolidaySpecial(View):
    def get(self, request):
        return render(request, 'pages/holidaySpecial.html')

class SamsungVN(View):
    def get(self, request):
        return render(request, 'pages/samsungVN.html')

class EllieTrangNgo(View):
    def get(self, request):
        return render(request, 'pages/EllieTrangNgo.html')

class About(View):
    def get(self, request):
        return render(request, 'pages/about.html')

class Contact(View):
    def get(self, request):
        return render(request, 'pages/contact.html')

class GoogleVerify(View):
    def get(self, request):
        return render(request, 'pages/googlec54ae7914c848522.html')

class Dashboard(View):

    def get(self, request):
        return render(request, 'pages/user-dash.html', {'GOOGLE_RECAPTCHA_SECRET_KEY': settings.GOOGLE_RECAPTCHA_SITE_KEY})

    def post(self, request):
        # Form Params
        email = request.POST.get('email')
        password = request.POST.get('password')
        request_type = request.POST.get('type')
        facebook_token = request.POST.get('facebook_token')
        # test the google recaptcha
        CAPTCHA_URL = settings.CAPTCHA_URL
        values = {
            'secret': settings.GOOGLE_RECAPTCHA_SECRET_KEY,
            'response': request.POST.get(u'g-recaptcha-response', None),
            'remoteip': request.META.get("REMOTE_ADDR", None),
        }
        captcha_response = requests.post(CAPTCHA_URL, params=values)
        result = json.loads(captcha_response.text)['success']

        LOGIN_URL = settings.LOGIN_URL
        TOKEN = settings.PRODUCTION_TOKEN
        headers = {"x-access-token": TOKEN}

        # Check if it is a fb login
        if request_type == 'fb_login':
            body = {"facebook_token": facebook_token}
            response = requests.post(LOGIN_URL, headers=headers, json=body)
            if response.status_code == 200:
                session_token = json.loads(response.text)['session']
                return render(request, 'pages/delete.html', {"session_token": session_token, "email": 'facebook', "facebook_token": facebook_token })
            else:
                error = 'Invalid email/password'
                return render(request, 'pages/user-dash.html', {'error': error})

        #handle delete request form. This elif allows using post as a faux delete request
        elif request_type == 'delete':
            session_token = request.POST.get('session-token')
            email = request.POST.get('email')
            password = request.POST.get('password')
            facebook_token = request.POST.get('facebook_token')
            delete_headers = {"x-access-token": TOKEN, "x-session-token": session_token}
            if(email=='facebook'):
                body = {"type": "facebook", "facebook_token": facebook_token}
            else:
                body = {"password": password}
            # response = requests.delete(settings.DELETE_URL, headers=delete_headers, json=body)
            response = requests.delete(settings.DELETE_URL, headers=delete_headers, json=body)
            error = "Your account was successfully deleted. If you changed your mind, please sign up again."
            if(response.status_code == 200):
                return render(request, 'pages/login.html', {"error": error})
            elif(response.status_code == 500):
                return render(request, 'pages/user-dash.html', {"error": error})
            else:
                return render(request, 'pages/user-dash.html', {"error": "Your account was not deleted. Please try again."})

        #regular email and password flow
        else:
            # Make call to user server
            body = {"email": email, "password": password}

            response = requests.post(LOGIN_URL, headers=headers, json=body)
            if response.status_code == 200:
                session_token = json.loads(response.text)['session']
                #check if captcha is valid
                if result:
                    if (email == "vu@elsanow.io" or email == "vien@elsanow.io"):
                        return render(request, 'pages/admin.html', {"session_token": session_token, "email": email, "password": password})
                    else:
                        return render(request, 'pages/delete.html', {"session_token": session_token, "email": email, "password": password})
                else:
                    return render(request, 'pages/user-dash.html', {"error": "Only humans allowed!"})
            else:
                return render(request, 'pages/user-dash.html', {"error": "Invalid email/password."})


class LoginView(View):

    def get(self, request):
        return render(request, 'pages/login.html', {'GOOGLE_RECAPTCHA_SITE_KEY': settings.GOOGLE_RECAPTCHA_SITE_KEY})

    def post(self, request):
        # Form Params
        email = request.POST.get('email')
        password = request.POST.get('password')
        voucher = request.POST.get('voucher')
        request_type = request.POST.get('type')
        server = request.POST.get('server')
        facebook_token = request.POST.get('facebook_token')
        # test the google recaptcha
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
        headers = {"x-access-token": TOKEN}
        #debug
        logging.debug(LOGIN_URL, TOKEN)

        # Check if it is a fb login
        if request_type == 'fb_login':
            body = {"facebook_token": facebook_token}
            response = requests.post(LOGIN_URL, headers=headers, json=body)
            if response.status_code == 200:
                session_token = json.loads(response.text)['session']
                # check if voucher exists in hidden field
                if voucher != "":
                    logging.debug("voucher is not null", voucher)
                    voucher_headers = {"x-access-token": TOKEN, "x-session-token": session_token}
                    VOUCHER_URL = BASE_VOUCHER_URL + voucher
                    # activate voucher with voucher in url
                    response = requests.post(VOUCHER_URL, headers=voucher_headers)
                    return render(request, 'pages/results.html')
                # render redeem form after login
                return render(request, 'pages/redeem.html', {"session_token": session_token, "server": server})
            else:
                error = 'Invalid email/password'
                return render(request, 'pages/login.html', {'error': error})

        else:
            body = {"email": email, "password": password}
            response = requests.post(LOGIN_URL, headers=headers, json=body)
            # Make call to user server
            if response.status_code == 200:
                session_token = json.loads(response.text)['session']
                if result:
                    # check if voucher exists in hidden field
                    if voucher != "":
                        logging.debug("voucher is not null", voucher)
                        voucher_headers = {"x-access-token": TOKEN, "x-session-token": session_token}
                        VOUCHER_URL = BASE_VOUCHER_URL + voucher
                        # activate voucher with voucher in url
                        response = requests.post(VOUCHER_URL, headers=voucher_headers)
                        return render(request, 'pages/results.html')
                    # render redeem form after login
                    return render(request, 'pages/redeem.html', {"session_token": session_token, "server": server})
                else:
                    return render(request, 'pages/login.html', {"error": "Only humans allowed!"})
            else:
                logging.debug("error", response.status_code, response.text, body)
                error = 'Invalid email/password'
                return render(request, 'pages/login.html', {'error': error})

class RedeemVoucherView(View):

    def get(self, request):
        return render(request, 'pages/login.html')

    def post(self, request):

        logging.debug("Form params: %s", request.body)
        # Params to post to user server
        session_token = request.POST.get('session_token')
        server = request.POST.get('server')
        voucher = request.POST.get('voucher')

        # Change token and url if server is staging
        if server == 'staging':
            TOKEN = settings.DEVELOPMENT_TOKEN
            VOUCHER_BASE_URL = settings.STAGING_VOUCHER_URL
        else:
            TOKEN = settings.PRODUCTION_TOKEN
            VOUCHER_BASE_URL = settings.VOUCHER_URL
        headers = {"x-access-token": TOKEN, "x-session-token": session_token}
        VOUCHER_URL = VOUCHER_BASE_URL + voucher
        # print("***********", headers)
        # Make call to user server
        response = requests.post(VOUCHER_URL, headers=headers)
        logging.debug(response.status_code, response.text)
        if response.status_code == 202:
            return render(request, 'pages/results.html')
        #check if user already adds voucher to account
        elif response.status_code == 400:
            error = json.loads(response.text)['message']
            #customize message
            if 'depleted' in error:
                error = "Voucher " + voucher + " has been redeemed and cannot be used again"
            elif 'already' in error:
                error = "You have already redeemed this type of voucher and cannot redeem another voucher. If you think this is a mistake, please contact support@elsanow.io"
            return render(request, 'pages/redeem.html', {'error': error, 'session_token': session_token})

        else:
            return render(request, 'pages/redeem.html', {'error': "Invalid Code", 'session_token': session_token})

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
        # change urls and tokens there's a server params in url
        if server == 'staging':
            SIGNUP_URL = settings.STAGING_SIGNUP_URL
            TOKEN = settings.DEVELOPMENT_TOKEN
        else:
            SIGNUP_URL = settings.SIGNUP_URL
            TOKEN = settings.PRODUCTION_TOKEN
        headers = {"x-access-token": TOKEN}
        # check if it is a fb signup
        if request_type == "fb_signup":
            body = {"facebook_token": facebook_token, "finish_onboard": finish_onboard}
        else:
            body = {"email": email, "password": password, "finish_onboard": finish_onboard, "username": username}
        # make call to user server
        response = requests.post(SIGNUP_URL, headers=headers, json=body)
        logging.debug("sign_up resquests: ", response.text, response.status_code)

        if response.status_code == 201:
            #sign users in after they have successfully signed up
            login_response = requests.post(settings.LOGIN_URL, headers=headers, json=body)
            logging.debug("login requests: ", login_response.text, login_response.status_code)
            #get session token to pass to voucher
            session_token = json.loads(login_response.text)['session']
            return render(request, 'pages/redeem.html', {"welcome_message": "Welcome to Elsa!", "server": server, "session_token": session_token})
        elif response.status_code == 409:
            return render(request, 'pages/login.html', {"error": "Email already exists. Please sign in."})

        else:
            return render(request, 'pages/login.html', {"error": "Email already exists. Please sign in."})


def resetPassword(request):
    if request.method == 'POST':
        email = request.POST.get('email')
        server = request.POST.get('pw-server')
        if server == "staging":
            PASSWORD_RESET_URL = settings.STAGING_PASSWORD_RESET_URL + email
            TOKEN = settings.DEVELOPMENT_TOKEN
        else:
            PASSWORD_RESET_URL = settings.PASSWORD_RESET_URL + email
            TOKEN = settings.PRODUCTION_TOKEN
        headers = {"x-access-token": TOKEN}
        response = requests.get(PASSWORD_RESET_URL, headers=headers)
        logging.debug(response.status_code, response.text)
        message = json.loads(response.text)['message']
        if response.status_code == 200:
            return render(request, 'pages/login.html', {"error": message})
        else:
            return render(request, 'pages/login.html', {"error": "Invalid Email Address"})

def test(request):
    if request.method == 'GET':
        return render(request, 'pages/test.html')

def sitemap(request):
    if request.method == 'GET':
        return render(request, 'pages/sitemap.xml')


def unsubscribe(request):
    if request.method == 'GET':
        return render(request, 'pages/unsubscribe.html')

def markdown_template(name):
    path = os.path.join(os.path.abspath(os.path.dirname(__file__)), "../templates/%s" % name)
    logging.info("Markdown template at %s", path)
    with open(path) as f:
        return mistune.markdown(f.read())


class MarkdownView(TemplateView):
    template_name = "markdown.html"
    markdown = None

    def get_context_data(self, **kwargs):
        context = super(MarkdownView, self).get_context_data(**kwargs)
        context["markdown"] = self.markdown
        return context


class PrivacyView(MarkdownView):
    markdown = markdown_template("privacy.md")


class TermsView(MarkdownView):
    markdown = markdown_template("terms.md")
