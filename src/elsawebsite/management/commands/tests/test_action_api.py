import json

from django.core.management.base import BaseCommand, CommandError
from django.http import HttpRequest
from api.views_assessment_test import SaveAction


class Command(BaseCommand):
    help = 'Closes the specified poll for voting'

    def add_arguments(self, parser):
        pass

    def handle(self, *args, **options):
        data = {
            'client_id': '03',
            'cookie_id': '01-17',
            'sentence_id': '2',
            'sentence': 'Hello',
            'score': 10,
            'score_detail': {'native_score': 10},
            'action': 'close',
            'user_info': {'scores': [10, 11]},
        }
        request = HttpRequest()
        # request._body = json.dumps(data)
        request.POST._mutable = True
        request.POST.update(data)
        print(SaveAction().post(request).serialize())
