import json

from django.core.management.base import BaseCommand, CommandError
from django.http import HttpRequest

from api.models import YouthUnionSchool
from api.views_youth_union import UnionSchoolView


class Command(BaseCommand):
    help = 'Test api'

    def add_arguments(self, parser):
        pass

    def handle(self, *args, **options):
        # x = YouthUnionSchool.objects.filter(
        #     province_id='01',
        #     district_id='01-17'
        # )
        # print(list(x))
        data = {
            'province': '01',
            'district': '01-17',
        }
        request = HttpRequest()
        # request._body = json.dumps(data)
        request.GET._mutable = True
        request.GET.update(data)
        print(UnionSchoolView().get(request).serialize())

