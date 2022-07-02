import json

from django.conf import settings
from django.core.paginator import Paginator, PageNotAnInteger, EmptyPage
from django.db import IntegrityError
from django.shortcuts import render
from django.utils.translation import ugettext_lazy
from django.views import View
from django.http import HttpResponseNotFound, HttpResponse
from .models import Combo, BasicProduct
import logging
from django.utils import timezone
from datetime import datetime
logger = logging.getLogger(__name__)


def to_date(s):
    x = timezone.datetime.fromisoformat(s)
    if settings.USE_TZ:
        return x.astimezone(timezone.utc)
    else:
        return x


class Edit(View):
    _models = Combo
    keys = ['combo_name', 'active', 'effective', 'expire', 'data']
    _template = 'vn/combo/edit.html'

    def get(self, request, _id):
        context = {
            'title': 'Edit Combo',
            'description': '',
            'keys': self.keys,
            'basic_products': BasicProduct.objects.all()
        }
        try:
            rows = self._models.objects.get(id=_id)
        except:
            return HttpResponseNotFound('<h1>Page not found</h1>')
        context['rows'] = rows
        return render(request, self._template, context)

    def post(self, request, _id):
        data = request.POST.dict()
        data['data'] = json.loads(data['data'])
        data['effective'] = to_date(data['effective'])
        data['expire'] = to_date(data['expire'])
        try:
            self._models.objects.update_or_create(defaults=data, id=_id)
        except IntegrityError as e:
            return HttpResponse(json.dumps({'error': str(e)}), content_type='application/json', status=200)
        return HttpResponse(json.dumps({'success': _id}), content_type='application/json', status=200)


class Duplicate(Edit):
    def post(self, request, _id):
        data = request.POST.dict()
        data['data'] = json.loads(data['data'])
        data['effective'] = to_date(data['effective'])
        data['expire'] = to_date(data['expire'])
        try:
            p = self._models.objects.create(**data)
        except IntegrityError as e:
            return HttpResponse(json.dumps({'error': str(e)}), content_type='application/json', status=200)
        return HttpResponse(json.dumps({'success': p.id}), content_type='application/json', status=200)


class Add(View):
    _models = Combo
    keys = ['combo_name', 'active', 'effective', 'expire', 'data']
    _template = 'vn/combo/edit.html'

    def get(self, request):
        context = {
            'title': 'Create landing page',
            'description': '',
            'keys': self.keys,
            'basic_products': BasicProduct.objects.all()
        }
        return render(request, self._template, context)

    def post(self, request):
        data = request.POST.dict()
        data['data'] = json.loads(data['data'])
        data['effective'] = to_date(data['effective'])
        data['expire'] = to_date(data['expire'])
        try:
            p = self._models.objects.create(**data)
        except IntegrityError as e:
            return HttpResponse(json.dumps({'error': str(e)}), content_type='application/json', status=200)
        return HttpResponse(json.dumps({'success': p.id}), content_type='application/json', status=200)


class Tool(View):
    _models = Combo
    keys = ['combo_name', 'active', 'effective', 'expire', 'created']
    _template = 'vn/list_items.html'
    edit_url = 'edit/'
    add_url = 'new/'
    dup_url = 'dup/'

    def query(self):
        return self._models.objects.all()

    def process_paginator(self, rows, page, page_size):
        paginator = Paginator(rows, page_size)

        try:
            data = paginator.page(page)
        except PageNotAnInteger:
            data = paginator.page(1)
        except EmptyPage:
            data = paginator.page(paginator.num_pages)

        return data

    def get_rows(self, request):
        today = timezone.now().date()

        page = request.GET.get('page', 1)
        page_size = request.GET.get('page_size', 100)

        rows = self.query().values('id', *self.keys).order_by('created')
        print(rows)
        if len(rows) == 0:
            return []

        data = self.process_paginator(rows, page, page_size)

        return data

    def get(self, request):
        context = {
            'title': 'Combo list',
            'description': 'List of product combo',
            'keys': self.keys,
            'keys_more': self.keys,
            'search_term': 'Seach ...',
            'date_filter': 'no',
            'edit_url': self.edit_url,
            'add_url': self.add_url,
            'dup_url': self.dup_url,
        }
        rows = self.get_rows(request)
        context['rows'] = rows
        print(context)
        return render(request, self._template, context)

    def post(self, request):
        context = {
            'title': 'Growth landing pages',
            'description': 'List of landing page configurations',
            'keys': self.keys,
            'keys_more': self.keys,
            'search_term': 'Seach url ...',
            'date_filter': 'no',
            'edit_url': self.edit_url,
            'add_url': self.add_url,
            'dup_url': self.dup_url,
        }
        query = request.POST.get('query', '')

        rows = self.query()

        rows = rows.filter(url_id=query)
        rows = rows.values(*self.keys).order_by('created')

        context['rows'] = self.process_paginator(rows, 1, 100)

        return render(request, self._template, context)

    @staticmethod
    def get_item(obj, field_name):
        try:
            return obj[field_name]
        except (TypeError, KeyError):
            return getattr(obj, field_name)
