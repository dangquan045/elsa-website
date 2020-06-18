import requests
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = ''

    def add_arguments(self, parser):
        pass

    def sign_up_user(self, email, password, user_ip):
        body = {"email": email, "password": password,
                "finish_onboard": False, "username": email}
        if settings.ENVIRON == 'DEV':
            SIGNUP_URL = settings.STAGING_SIGNUP_URL
            TOKEN = settings.DEVELOPMENT_TOKEN
            LOGIN_URL = settings.STAGING_LOGIN_URL
        else:
            LOGIN_URL = settings.APP_LOGIN_URL
            SIGNUP_URL = settings.SIGNUP_URL
            TOKEN = settings.PRODUCTION_TOKEN
        headers = {"x-access-token": TOKEN, "X-Forwarded-For": user_ip, "cf-connecting-ip": user_ip}
        response = requests.post(SIGNUP_URL, headers=headers, json=body)
        print(response.text, response.status_code)
        return 1

    def login_user(self, email, password, user_ip):
        body = {"email": email, "password": password,
                "finish_onboard": False, "username": email}
        if settings.ENVIRON == 'DEV':
            SIGNUP_URL = settings.STAGING_SIGNUP_URL
            TOKEN = settings.DEVELOPMENT_TOKEN
            LOGIN_URL = settings.STAGING_LOGIN_URL
        else:
            LOGIN_URL = settings.APP_LOGIN_URL
            SIGNUP_URL = settings.SIGNUP_URL
            TOKEN = settings.PRODUCTION_TOKEN
        headers = {"x-access-token": TOKEN, "X-Forwarded-For": user_ip, "cf-connecting-ip": user_ip}
        response = requests.post(LOGIN_URL, headers=headers, json=body)
        print(response.text, response.status_code)

    def handle(self, *args, **options):
        # write code here
        # self.sign_up_user('viethungs13@yahoo.com.vn', '123456', '127.0.0.1')
        self.login_user('viethungs13@yahoo.com.vn', '123456', '127.0.0.1')
        pass
