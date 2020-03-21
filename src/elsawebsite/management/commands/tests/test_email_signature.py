import json

from django.core.management.base import BaseCommand, CommandError
from datetime import timedelta
from django.utils import timezone

from elsawebsite.utilities_views import LandingCovid19GlobalView
from elsawebsite.utils import payment_portal


class Command(BaseCommand):
    help = 'Test dhl'

    def add_arguments(self, parser):
        pass

    def handle(self, *args, **options):
        print(LandingCovid19GlobalView.base64_encode('abcd'))
        link = LandingCovid19GlobalView.generate_link('xxx', 'yyy', 'zzz')
        print(link)
        print(LandingCovid19GlobalView.get_email_content('Hung', link))
        _ = link.split('?code=')[-1]
        print(_)
        _ = json.loads(LandingCovid19GlobalView.base64_decode(_))
        print(_)
        assert _['signature'] == payment_portal.PayPalTweak.sign('{code}_{email}_{name}_{membership}'.format(**_))
