import json
import requests

from django.core.management.base import BaseCommand, CommandError
from django.http import HttpRequest
from api.views_account import ProfileView


class Command(BaseCommand):
    help = 'Closes the specified poll for voting'

    def add_arguments(self, parser):
        pass

    def handle(self, *args, **options):
        data = {
            'appsflyer': '20d6f977-a0d7-4bd9-af6d-a5da430df2a4-o',
            'learning_commitment': '10',
            'learning_purpose': 'Travel',
            'native_language': 'Arabic',
            'self_proficiency': '1',
            'session_token': "F3S0w0bysBQFdbjtxpFurkESSeCjxf4zDmt05kDPJolVU7um0Z5m7jsJlMtxjTj4EX0LkeikIJbRk4MO/Tw8moZEQJ1QjnE/ia+hrgEe2g2mjmykQy/SIemshzA2sjzUkbIoXbVrbc1wFuyhBYWXPbwMGEexCfjaaf+if9MoUCUbAWfaKopokMQL5QkJa+/1pj6bJMhrjIA8rPC1OERmVQ=="
        }
        request = HttpRequest()
        request._body = json.dumps(data)
        print(ProfileView().patch(request).serialize())
