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

    def login_guess_user(self, user_ip, session=''):
        SIGNUP_URL = settings.STAGING_SIGNUP_URL
        TOKEN = settings.DEVELOPMENT_TOKEN
        LOGIN_URL = settings.STAGING_LOGIN_URL
        headers = {"x-access-token": TOKEN if not session else session, "X-Forwarded-For": user_ip, "cf-connecting-ip": user_ip}
        print(LOGIN_URL)
        response = requests.post(LOGIN_URL, headers=headers)
        print(response.text, response.status_code)

    def signup_guest_user(self, email, password, user_ip, session_token):
        body = {"email": email, "password": password,
                "finish_onboard": True, "username": email, "is_guest": True}
        SIGNUP_URL = settings.STAGING_SIGNUP_URL
        TOKEN = settings.DEVELOPMENT_TOKEN
        LOGIN_URL = settings.STAGING_LOGIN_URL
        headers = {"x-access-token": session_token, "X-Forwarded-For": user_ip, "cf-connecting-ip": user_ip}
        response = requests.post(SIGNUP_URL, headers=headers, json=body)
        print(response.text, response.status_code)
        return 1

    def handle(self, *args, **options):
        # write code here
        # self.sign_up_user('viethungs13@yahoo.com.vn', '123456', '127.0.0.1')
        # self.login_user('viethungs13@yahoo.com.vn', '123456', '127.0.0.1')
        # self.login_guess_user('127.0.0.1')
        res = {"message": "Hello stranger.", "session": "F3S0w0bysBQFdbjtxpFurpybV+EOa9P9qjTxb6Z0ZXcrA4m/xEuEPS8jQfhA0exbMNbau3DMap35xQaBeUpzgmecC/uj92t0oIXhuLiFhuoM6i0rryJ0gzBNZ7c+uz5kyrcCn6hu+N1rwVpU3/hMPRXd7SX92jGFBNpUTqz1/Z1q5nuRufp68EHKO+pZzErsuoO29ZdfXUfGqqa1Z14WIw==", "refresh_token": "72058838", "profile": {"external_id": "NB0OHlInFAgXHAErXSg6BjY4GwV/I3UhAwtYODtvIAU="}}

        # self.signup_guest_user('viethungs14@yahoo.com.vn', '123456', '127.0.0.1', 'F3S0w0bysBQFdbjtxpFurpybV+EOa9P9qjTxb6Z0ZXcrA4m/xEuEPS8jQfhA0exbMNbau3DMap35xQaBeUpzgmecC/uj92t0oIXhuLiFhuoM6i0rryJ0gzBNZ7c+uz5kyrcCn6hu+N1rwVpU3/hMPRXd7SX92jGFBNpUTqz1/Z1q5nuRufp68EHKO+pZzErsuoO29ZdfXUfGqqa1Z14WIw==')
        # self.login_user('viethungs14@yahoo.com.vn', '123456', '127.0.0.1')
        self.login_guess_user('127.0.0.1', res['session'])
        pass
