from django.views.generic import TemplateView
import mistune
from django.shortcuts import render
from django.conf import settings
import requests
import json

session_token = ''

def login(request):
    global session_token
    if request.method   == 'GET':
        return render(request, 'pages/login.html', {'GOOGLE_RECAPTCHA_SITE_KEY': settings.GOOGLE_RECAPTCHA_SITE_KEY})

    elif request.method == 'POST':
        # Form Params
        email           = request.POST.get('email')
        password        = request.POST.get('password')
        voucher         = request.POST.get('voucher')
        request_type    = request.POST.get('type')
        facebook_token  = request.POST.get('facebook_token')
        # test the google recaptcha
        url = "https://www.google.com/recaptcha/api/siteverify"
        values = {
            'secret': settings.GOOGLE_RECAPTCHA_SECRET_KEY,
            'response': request.POST.get(u'g-recaptcha-response', None),
            'remoteip': request.META.get("REMOTE_ADDR", None),
        }
        captcha_response = requests.post(url, params=values)
        result = json.loads(captcha_response.text)['success']

        headers      = {"x-access-token": "development-token"}
        url          = "https://sus.elsanow.co/api/v1/account/login"
        # Check if it is a fb login
        if request_type == 'fb_login':
            body     = {"facebook_token": facebook_token}
            response     = requests.post(url, headers=headers, json=body)
            if response.status_code == 200:
                session_token = json.loads(response.text)['session']
                # check if voucher exists in hidden field
                if voucher   != "":
                    print("voucher is not null", voucher)
                    voucher_headers  = {"x-access-token": "development-token", "x-session-token": session_token}
                    url      = "https://sus.elsanow.co/voucher/"+voucher
                    # activate voucher with voucher in url
                    response = requests.post(url, headers=voucher_headers)
                    return render(request, 'pages/results.html')
                # render redeem form after login
                return render(request, 'pages/redeem.html')
            else:
                error        = 'Invalid email/password'
                return render(request, 'pages/login.html', {'error': error})
        else:
            body     = {"email": email, "password": password}
            response     = requests.post(url, headers=headers, json=body)
            # Make call to user server
            if response.status_code == 200:
                session_token = json.loads(response.text)['session']
                if result:
                    # check if voucher exists in hidden field
                    if voucher   != "":
                        print("voucher is not null", voucher)
                        voucher_headers  = {"x-access-token": "development-token", "x-session-token": session_token}
                        url      = "https://sus.elsanow.co/voucher/"+voucher
                        # activate voucher with voucher in url
                        response = requests.post(url, headers=voucher_headers)
                        return render(request, 'pages/results.html')
                    # render redeem form after login
                    return render(request, 'pages/redeem.html')
                else:
                    return render(request, 'pages/login.html', {"error": "Only humans allowed!"})
            else:
                print("error", response.status_code, response.text, body)
                error        = 'Invalid email/password'
                return render(request, 'pages/login.html', {'error': error})


def redeemVoucher(request):
    # Get session_token from login
    global session_token
    if request.method   == 'GET':
        return render(request, 'pages/results.html')

    elif request.method == 'POST':
        # Params to post to user server
        voucher         = request.POST.get('voucher')
        headers         = {"x-access-token": "development-token", "x-session-token": session_token}
        url             = "https://sus.elsanow.co/voucher/" + voucher
        # Make call to user server
        response        = requests.post(url, headers=headers)
        if response.status_code == 202:
            return render(request, 'pages/results.html')
        else:
            return render(request, 'pages/redeem.html', {'error': 'Invalid Code'})

def signUp(request):
    if request.method   == 'POST':
        # form params
        username        = request.POST.get('username')
        email           = request.POST.get('email')
        password        = request.POST.get('password')
        finish_onboard  = request.POST.get('finish_onboard')
        facebook_token  = request.POST.get('facebook_token')
        request_type    = request.POST.get('type')
        headers         = {"x-access-token": "development-token"}
        # check if it is a fb signup
        if request_type == "fb_signup":
            body        = {"facebook_token": facebook_token, "finish_onboard": finish_onboard}
        else:
            body        = {"email": email, "password": password, "finish_onboard": finish_onboard, "username": username}
        url             = "https://sus.elsanow.co/api/v1/account"
        # make call to user server
        response        = requests.post(url, headers=headers, json=body)
        if response.status_code   == 201:
            return render(request, 'pages/redeem.html', {"welcome_message": "Welcome to Elsa!"})
        elif response.status_code == 409:
            return render(request, 'pages/login.html', {"error": "Email already exists. Please sign in."})

def resetPassword(request):
    if request.method == 'POST':
        email    = request.POST.get('email')
        headers  = {"x-access-token": "development-token"}
        url      = "https://sus.elsanow.co/api/v1/password/reset?e=" + email
        response = requests.get(url, headers=headers)
        print(response.status_code, response.text)
        message = json.loads(response.text)['message']
        if response.status_code == 200:
            return render(request, 'pages/login.html', {"error": message})
        else:
            return render(request, 'pages/login.html', {"error": "Invalid Email Address"})
def markdown_template(name):
    with open("templates/%s" % name) as f:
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
