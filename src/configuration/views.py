import json

from django.conf import settings
from django.db import IntegrityError
from django.shortcuts import render
from django.views import View
from django.http import HttpResponseNotFound, HttpResponse

from .data import CONFIGURATION_GLOBAL_KEY, update_configuration, configuration, CONFIGURATION_DEV
from .models import Configuration
import logging
from django.utils import timezone
logger = logging.getLogger(__name__)


def to_date(s):
    x = timezone.datetime.fromisoformat(s)
    if settings.USE_TZ:
        return x.astimezone(timezone.utc)
    else:
        return x


class ConfigGet(View):
    http_method_names = ['get']

    def get(self, request):
        return HttpResponse(json.dumps(configuration()), content_type='application/json', status=200)


class Update(View):
    def get(self, request):
        data_id = request.GET.get('data_id', 2)
        key = request.GET.get('data_key', CONFIGURATION_DEV)
        data = Configuration.objects.get(id=data_id)
        update_configuration(data.info, key=key)
        return HttpResponse('DONE!')


class ConfigEdit(View):
    _models = Configuration
    keys = ['name', 'info']
    nav_links = [
        {'name': 'sea', 'label': 'SEA website', 'link': '/config/edit/global'},
        {'name': 'release', 'label': 'Release', 'link': '/config/edit/release'},
        {'name': 'info', 'label': 'ELSA Info', 'link': '/config/edit/elsa-info'},
        {'name': 'currency', 'label': 'Ratio', 'link': '/config/currency'},
        {'name': 'variable', 'label': 'View all', 'link': '/config/check-variables'},
    ]
    nav_active = 'sea'
    _template = 'vn/edit_form_configuration.html'
    key = CONFIGURATION_GLOBAL_KEY
    allow_keys = ['affiliate_vn', 'shopee_discount', 'payment_vn_online_discount_hook', "THBVND", "IDRVND", "TWDVND", "PHPVND", "SGDVND", "HKDVND", "BRLVND", "JPYVND",
                  'payment_th_online_discount_hook', 'hide_vts_momo', 'payment_id_online_discount_hook', 'payment_br_online_discount_hook']

    def get(self, request):
        context = {
            'title': 'Global configuration',
            'description': '',
            'keys': self.keys,
            'name': 'hide',
            'allow_keys': self.allow_keys,
            'menus': self.nav_links,
            'nav_active': self.nav_active
        }
        try:
            rows = self._models.objects.get(id=1)
        except:
            return HttpResponseNotFound('<h1>Page not found</h1>')
        context['rows'] = rows
        return render(request, self._template, context)

    def post(self, request):
        _id = 1
        data = request.POST.dict()
        data['info'] = json.loads(data['info'])
        try:
            obj = self._models.objects.get(id=_id)
            obj.info.update(data['info'])
            data['info'] = obj.info
            obj, _ = self._models.objects.update_or_create(defaults=data, id=_id)
            self.update_cache(obj)
        except IntegrityError as e:
            return HttpResponse(json.dumps({'error': str(e)}), content_type='application/json', status=200)
        return HttpResponse(json.dumps({'success': _id, **data}), content_type='application/json', status=200)

    def update_cache(self, obj):
        update_configuration(obj.info, key=self.key)
        # print(CONFIGURATION_DATA[CONFIGURATION_GLOBAL_KEY])


class ConfigEditElsaInfo(ConfigEdit):
    allow_keys = ['app']
    nav_active = 'info'


class ConfigEditRelease(ConfigEdit):
    allow_keys = ['release']
    nav_active = 'release'