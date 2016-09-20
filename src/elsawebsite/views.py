from django.views.generic import TemplateView
import mistune
from django.shortcuts import render
import requests
import json

session_token = ''

def login(request):
    global session_token
    if request.method   == 'GET':
        return render(request, 'pages/login.html')

    elif request.method == 'POST':
        # Get params
        email    = request.POST.get('email')
        password = request.POST.get('password')
        voucher  = request.POST.get('voucher')
        # User server params
        body     = {"email": email, "password": password}
        headers  = {"x-access-token": "development-token"}
        url      = "https://sus.elsanow.co/api/v1/account/login"

        response = requests.post(url, headers=headers, json=body)
        if response.status_code == 200:
            print ("success", response.status_code, response.text)
            session_token = json.loads(response.text)['session']
            if voucher != "":
                voucher_headers  = {"x-access-token": "development-token", "x-session-token": session_token}
                url      = "https://sus.elsanow.co/voucher/"+voucher
                response = requests.post(url, headers=voucher_headers)
                print(response.status_code, response.text)
                return render(request, 'pages/results.html')
            return render(request, 'pages/redeem.html')
        else:
            print("error", response.status_code, response.text, body)
            error_message = 'Invalid email/password'
            return render(request, 'pages/login.html', {'error': error_message})

def redeemVoucher(request):
    # Get session_token from login
    global session_token
    if request.method   == 'GET':
        return render(request, 'pages/login.html')

    elif request.method == 'POST':
        # Params to post to user server
        voucher  = request.POST.get('voucher')
        headers  = {"x-access-token": "development-token", "x-session-token": session_token}
        url      = "https://sus.elsanow.co/voucher/"+voucher
        # Post to user server
        response = requests.post(url, headers=headers)
        print (response.status_code, response.text, headers)
        if response.status_code == 202:
            return render(request, 'pages/results.html')
        else:
            return render(request, 'pages/redeem.html', {'error': 'Invalid Code'})

def signUp(request):
    if request.method   == 'POST':
        name     = request.POST.get('name')
        email    = request.POST.get('email')
        password = request.POST.get('password')
        print (name, email, password)
        return render(request, 'pages/redeem.html')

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
