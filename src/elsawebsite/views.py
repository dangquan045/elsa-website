import os
import json
import requests
import mistune
from django.views.generic import TemplateView
from django.views import View
from django.shortcuts import render
from django.conf import settings

# class CareersView(View):
#     def get(self, request):
#         return render(request, 'pages/careers.html')
#
# class MediaView(View):
#     def get(self, request):
#         return render(request, 'pages/media.html')

def test(request):
    if request.method == 'GET':
        return render(request, 'pages/login.html')


class LoginView(View):

    def get(self, request):
        return render(request, 'pages/login.html', {'GOOGLE_RECAPTCHA_SITE_KEY': settings.GOOGLE_RECAPTCHA_SITE_KEY})

    def post(self, request):
        # Form Params
        email = request.POST.get('email')
        password = request.POST.get('password')
        voucher = request.POST.get('voucher')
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

        headers = {"x-access-token": "development-token"}
        LOGIN_URL = settings.LOGIN_URL
        # Check if it is a fb login
        if request_type == 'fb_login':
            body = {"facebook_token": facebook_token}
            response = requests.post(LOGIN_URL, headers=headers, json=body)
            if response.status_code == 200:
                session_token = json.loads(response.text)['session']
                # check if voucher exists in hidden field
                if voucher != "":
                    print("voucher is not null", voucher)
                    voucher_headers = {"x-access-token": "development-token", "x-session-token": session_token}
                    VOUCHER_URL = settings.VOUCHER_URL + voucher
                    # activate voucher with voucher in url
                    response = requests.post(VOUCHER_URL, headers=voucher_headers)
                    return render(request, 'pages/results.html')
                # render redeem form after login
                return render(request, 'pages/redeem.html', {"session_token": session_token})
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
                        print("voucher is not null", voucher)
                        voucher_headers = {"x-access-token": "development-token", "x-session-token": session_token}
                        VOUCHER_URL = settings.VOUCHER_URL + voucher
                        # activate voucher with voucher in url
                        response = requests.post(VOUCHER_URL, headers=voucher_headers)
                        return render(request, 'pages/results.html')
                    # render redeem form after login
                    return render(request, 'pages/redeem.html', {"session_token": session_token})
                else:
                    return render(request, 'pages/login.html', {"error": "Only humans allowed!"})
            else:
                print("error", response.status_code, response.text, body)
                error = 'Invalid email/password'
                return render(request, 'pages/login.html', {'error': error})

class RedeemVoucherView(View):

    def get(self, request):
        return render(request, 'pages/login.html')

    def post(self, request):
        # Params to post to user server
        session_token = request.POST.get('session_token')
        voucher = request.POST.get('voucher')
        headers = {"x-access-token": "development-token", "x-session-token": session_token}
        VOUCHER_URL = settings.VOUCHER_URL + voucher
        # Make call to user server
        response = requests.post(VOUCHER_URL, headers=headers)
        print(response.status_code, response.text)
        if response.status_code == 202:
            return render(request, 'pages/results.html')
        else:
            return render(request, 'pages/redeem.html', {'error': 'Invalid Code', 'session_token': session_token})

class SignUp(View):

    def post(self, request):
        # form params
        username = request.POST.get('username')
        email = request.POST.get('email')
        password = request.POST.get('password')
        finish_onboard = request.POST.get('finish_onboard')
        facebook_token = request.POST.get('facebook_token')
        request_type = request.POST.get('type')
        headers = {"x-access-token": "development-token"}
        # check if it is a fb signup
        if request_type == "fb_signup":
            body = {"facebook_token": facebook_token, "finish_onboard": finish_onboard}
        else:
            body = {"email": email, "password": password, "finish_onboard": finish_onboard, "username": username}
        SIGNUP_URL = settings.SIGNUP_URL
        # make call to user server
        response = requests.post(SIGNUP_URL, headers=headers, json=body)
        if response.status_code == 201:
            return render(request, 'pages/redeem.html', {"welcome_message": "Welcome to Elsa!"})
        elif response.status_code == 409:
            return render(request, 'pages/login.html', {"error": "Email already exists. Please sign in."})
        # else:
        #     print(response.text, response.status_code)


def resetPassword(request):
    if request.method == 'POST':
        email = request.POST.get('email')
        headers = {"x-access-token": "development-token"}
        PASSWORD_RESET_URL = settings.PASSWORD_RESET_URL + email
        response = requests.get(PASSWORD_RESET_URL, headers=headers)
        print(response.status_code, response.text)
        message = json.loads(response.text)['message']
        if response.status_code == 200:
            return render(request, 'pages/login.html', {"error": message})
        else:
            return render(request, 'pages/login.html', {"error": "Invalid Email Address"})

def markdown_template(name):
    with open(os.path.join(os.path.abspath(os.path.dirname(__file__)), "../templates/%s" % name)) as f:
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
