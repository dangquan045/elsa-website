import requests
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = 'Description: this is dummy job'

    def add_arguments(self, parser):
        # Named (optional) arguments
        parser.add_argument(
            '--email',
            help='Login email',
        )
        parser.add_argument(
            '--password',
            help='Login password',
        )
        pass

    def handle(self, *args, **options):
        # write code here to do job, print, debug
        if settings.ELSA_STAGE in ('development', 'staging'):
            LOGIN_URL = settings.STAGING_LOGIN_URL
            TOKEN = settings.DEVELOPMENT_TOKEN
        else:
            LOGIN_URL = settings.APP_LOGIN_URL
            TOKEN = settings.PRODUCTION_TOKEN
        headers = {
            "x-access-token": TOKEN,
            "X-Forwarded-For": '127.0.0.1',
            "cf-connecting-ip": '127.0.0.1',
            "elsa-app": 'website'
        }

        body = {"email": options['email'], "password": options['password']}
        response = requests.post(LOGIN_URL, headers=headers, json=body)
        print(response.json())
