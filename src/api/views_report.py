import csv
import json
import re
import ast

from django.http import HttpResponse
from django.shortcuts import render, redirect
from datetime import timedelta, datetime, time

from django.conf import settings
from django.views import View

from api.models import get_model, FreeVoucherPhoneLimit, Gsheet

from django.core.paginator import Paginator, EmptyPage, PageNotAnInteger
import logging

from elsawebsite.utils.gsheet import GsheetReport

PAYPAL_METHOD = settings.PAYPAL_METHOD
logger = logging.getLogger(__name__)


class ModelFreeVoucherView(View):
    _models = get_model('covid')
    null = False
    prefix = 'VN'
    keys = ['sms_code', 'phone', 'email', 'name', 'voucher', 'created', 'submit_form']
    keys_more = ['phone', 'email', 'name', 'voucher', 'created', 'sms_number', 'utm_source', 'grade-level',
                 'lead_source', 'lead_source_other']
    _template = 'vn/free_voucher.html'
    re_phone = re.compile("^[+]?[0-9]{2,15}$")

    def query(self):
        return self._models.objects.filter(voucher__isnull=self.null)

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
        today = datetime.now().date()
        previous = today - timedelta(1)

        page = request.GET.get('page', 1)
        page_size = request.GET.get('page_size', 15)
        from_date = request.GET.get('from_date', None)
        to_date = request.GET.get('to_date', None)

        try:
            if from_date:
                from_date = datetime.strptime(from_date, '%Y-%m-%d')
            else:
                from_date = datetime.combine(previous, time())

            if to_date:
                to_date = datetime.strptime(to_date, '%Y-%m-%d')
            else:
                to_date = datetime.combine(today, time())
        except:
            from_date = datetime.combine(previous, time())
            to_date = datetime.combine(today, time())

        if self.prefix == 'VN':
            self.keys = ['sms_code', 'phone', 'email', 'name', 'voucher', 'created']

        rows = self.query().values(*self.keys).order_by('created').filter(
            created__gte=from_date,
            created__lte=to_date
        )

        if len(rows) == 0:
            return []

        temp_data = []
        for row in rows:
            # print('==row', row)
            dict_submit_from = ast.literal_eval(row['submit_form']) if 'submit_form' in row else None
            temp_data.append({
                'phone': row['phone'] if 'phone' in row else '',
                'email': row['email'] if 'email' in row else '',
                'name': row['name'] if 'name' in row else '',
                'voucher': row['voucher'] if 'voucher' in row else '',
                'created': row['created'] if 'created' in row else '',
                'sms_number': row['sms_number'] if 'sms_number' in row else '',
                'sms_code': row['sms_code'] if 'sms_code' in row else '',
                'utm_source': row['utm_source'] if 'utm_source' in row else '',
                'grade-level': dict_submit_from[
                    'grade-level'] if dict_submit_from and 'grade-level' in dict_submit_from else '',
                'lead_source': dict_submit_from[
                    'lead_source'] if dict_submit_from and 'lead_source' in dict_submit_from else '',
                'lead_source_other': dict_submit_from[
                    'lead_source_other'] if dict_submit_from and 'lead_source_other' in dict_submit_from else '',
            })

        data = self.process_paginator(temp_data, page, page_size)

        return data

    def get(self, request):
        if self.prefix == 'VN':
            self.keys_more = ['sms_code', 'phone', 'email', 'name', 'voucher', 'created']

        context = {
            'title': 'Free Voucher',
            'description': 'Free voucher - support covid19',
            'keys': self.keys,
            'keys_more': self.keys_more
        }
        rows = self.get_rows(request)
        context['rows'] = rows
        return render(request, self._template, context)

    def post(self, request):
        if self.prefix == 'VN':
            self.keys_more = ['sms_code', 'phone', 'email', 'name', 'voucher', 'created']
        else:
            self.keys_more = ['phone', 'email', 'name', 'voucher', 'created', 'sms_number', 'utm_source', 'grade-level',
                              'lead_source', 'lead_source_other']

        context = {
            'title': 'Free Voucher',
            'description': 'Free voucher - support covid19',
            'keys': self.keys,
            'keys_more': self.keys_more
        }
        query = request.POST.get('query', '')

        rows = self.query()

        if query != 'export csv':
            if '@' in query:
                rows = rows.filter(email=query)
            if len(query) in [9, 10, 11] or self.re_phone.match(query):
                rows = rows.filter(phone=query)
            rows = rows.values(*self.keys).order_by('created')
        else:
            rows = rows.values(*self.keys).order_by('created')
            return self._export_csv(rows, self.keys)

        temp_data = []
        if self.prefix == 'TH' and 'submit_form' in self.keys:
            for row in rows:
                dict_submit_from = ast.literal_eval(row['submit_form']) if 'submit_form' in row else None
                dict_to_row = {key: row.get(key, '') for key in
                               ['phone', 'email', 'name', 'voucher', 'created', 'sms_number', 'sms_code', 'utm_source']}
                dict_to_submit = {key2: dict_submit_from.get(key2, '') for key2 in
                                  ['grade-level', 'lead_source', 'lead_source_other']}
                dict_to_row.update(dict_to_submit)
                temp_data.append(dict_to_row)

        context['rows'] = self.process_paginator(rows if self.prefix == 'VN' else temp_data, 1, 15)

        return render(request, self._template, context)

    def _export_csv(self, rows, keys):
        output = []
        response = HttpResponse(content_type='text/csv')
        writer = csv.writer(response)
        writer.writerow(keys)
        for row in rows:
            output.append([self.get_item(row, key) for key in keys])
        writer.writerows(output)
        return response

    @staticmethod
    def get_item(obj, field_name):
        try:
            return obj[field_name]
        except (TypeError, KeyError):
            return getattr(obj, field_name)


class ModelFreeVoucherNullView(ModelFreeVoucherView):
    null = True


class ModelFreeVoucherThView(ModelFreeVoucherView):
    null = False
    keys = ['phone', 'email', 'name', 'voucher', 'created', 'sms_number', 'utm_source', 'submit_form']
    keys_more = ['phone', 'email', 'name', 'voucher', 'created', 'sms_number', 'utm_source', 'grade-level',
                 'lead_source', 'lead_source_other']
    prefix = 'TH'
    phone_prefix = '+66'

    def query(self):
        return self._models.objects.filter(phone__startswith=self.phone_prefix)


# Create your views here.
class ModelFreeVoucherNullThView(ModelFreeVoucherView):
    null = True
    keys = ['sms_number', 'phone', 'email', 'name', 'voucher', 'created', 'utm_source', 'submit_form']
    keys_more = ['sms_number', 'phone', 'email', 'name', 'voucher', 'created', 'utm_source', 'grade-level',
                 'lead_source', 'lead_source_other']
    prefix = 'TH'
    _template = 'vn/free_voucher.html'
    phone_prefix = '+66'

    def query(self):
        return self._models.objects.filter(voucher__isnull=self.null, sms_number__isnull=False,
                                           phone__startswith=self.phone_prefix)


class ModelFreeVoucherJaView(ModelFreeVoucherThView):
    phone_prefix = '+81'


class ModelFreeVoucherNullJaView(ModelFreeVoucherNullThView):
    phone_prefix = '+81'


class ModelFreeVoucherAllView(ModelFreeVoucherView):
    _models = get_model('covallv')


class BaseListView(View):
    _models = None
    null = False
    prefix = 'VN'
    keys = ['updated', 'phone', 'email', 'membership', 'voucher', 'created']
    _template = 'vn/free_voucher.html'
    re_phone = re.compile("^[+]?[0-9]{2,15}$")
    title = 'List '
    description = 'List'

    def query(self):
        return self._models.objects.filter(voucher__isnull=self.null)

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
        today = datetime.now().date()
        previous = today - timedelta(1)

        page = request.GET.get('page', 1)
        page_size = request.GET.get('page_size', 15)
        from_date = request.GET.get('from_date', None)
        to_date = request.GET.get('to_date', None)

        try:
            if from_date:
                from_date = datetime.strptime(from_date, '%Y-%m-%d')
            else:
                from_date = datetime.combine(previous, time())

            if to_date:
                to_date = datetime.strptime(to_date, '%Y-%m-%d')
            else:
                to_date = datetime.combine(today, time())
        except:
            from_date = datetime.combine(previous, time())
            to_date = datetime.combine(today, time())

        rows = self.query().values(*self.keys).order_by('updated').filter(
            updated__gte=from_date,
            updated__lte=to_date
        )

        if len(rows) == 0:
            return []

        data = self.process_paginator(rows, page, page_size)
        return data

    def get(self, request):
        context = {
            'title': self.title,
            'description': self.description,
            'keys_more': self.keys,
        }
        rows = self.get_rows(request)
        context['rows'] = rows
        return render(request, self._template, context)

    def post(self, request):
        context = {
            'title': self.title,
            'description': self.description,
            'keys_more': self.keys,
        }
        query = request.POST.get('query', '')

        rows = self.query()

        if query != 'export csv':
            if '@' in query:
                rows = rows.filter(email=query)

            if len(query) in [9, 10, 11] or self.re_phone.match(query):
                rows = rows.filter(phone=query)
            rows = rows.values(*self.keys).order_by('updated')
        else:
            rows = rows.values(*self.keys).order_by('updated')
            return self._export_csv(rows, self.keys)

        context['rows'] = self.process_paginator(rows, 1, 15)

        return render(request, self._template, context)

    def _export_csv(self, rows, keys):
        output = []
        response = HttpResponse(content_type='text/csv')
        writer = csv.writer(response)
        writer.writerow(keys)
        for row in rows:
            output.append([self.get_item(row, key) for key in keys])
        writer.writerows(output)
        return response

    @staticmethod
    def get_item(obj, field_name):
        try:
            return obj[field_name]
        except (TypeError, KeyError):
            return getattr(obj, field_name)


class PhoneFreeVoucherView(BaseListView):
    _models = FreeVoucherPhoneLimit
    null = False
    prefix = 'VN'
    keys = ['phone', 'campaign', 'membership', 'sms_number', 'voucher', 'created']
    _template = 'vn/free_voucher.html'
    re_phone = re.compile("^[+]?[0-9]{2,15}$")
    title = 'Free Voucher'
    description = 'Free voucher - limited by phone'


class GsheetFailCases(BaseListView):
    _models = Gsheet
    _template = 'vn/gsheet_cases.html'
    title = 'Gsheet'
    description = 'Gsheet fail cases'

    def query(self):
        return self._models.objects.filter(flag=False)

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
        today = datetime.now().date()
        previous = today - timedelta(1)

        page = request.GET.get('page', 1)
        page_size = request.GET.get('page_size', 15)
        from_date = request.GET.get('from_date', None)
        to_date = request.GET.get('to_date', None)
        function = request.GET.get('function', None)
        try:
            if from_date:
                from_date = datetime.strptime(from_date, '%Y-%m-%d')
            else:
                from_date = datetime.combine(previous, time())

            if to_date:
                to_date = datetime.strptime(to_date, '%Y-%m-%d')
                to_date = to_date + timedelta(days=1)
            else:
                to_date = datetime.combine(today, time())
        except:
            from_date = datetime.combine(previous, time())
            to_date = datetime.combine(today, time())

        rows = self.query().filter(
            function=function,
            created__gte=from_date,
            created__lte=to_date
        ).order_by('created')
        # print(function, from_date, to_date, rows.query)
        if len(rows) == 0:
            return []
        processed_rows = []
        for row in rows:
            func = getattr(GsheetReport, row.function)
            processed_rows.extend(func(*json.loads(row.args), **json.loads(row.kwargs)))
        data = self.process_paginator(processed_rows, page, page_size)
        return data

    def get(self, request):
        context = {
            'title': self.title,
            'description': self.description,
        }
        rows = self.get_rows(request)
        context['rows'] = rows
        return render(request, self._template, context)

    def post(self, request):
        context = {
            'title': self.title,
            'description': self.description,
        }
        query = request.POST.get('query', '')

        rows = self.query()

        if query != 'export csv':
            if '@' in query:
                rows = rows.filter(email=query)
            processed_rows = []
            for row in rows:
                func = getattr(GsheetReport, row.function)
                processed_rows.extend(func(*json.loads(row.args), **json.loads(row.kwargs)))
        else:
            processed_rows = []
            for row in rows:
                func = getattr(GsheetReport, row.function)
                processed_rows.extend(func(*json.loads(row.args), **json.loads(row.kwargs)))
            return self._export_csv(processed_rows)

        context['rows'] = self.process_paginator(processed_rows, 1, 15)

        return render(request, self._template, context)

    def _export_csv(self, rows, keys=[]):
        output = []
        response = HttpResponse(content_type='text/csv')
        _time = datetime.now().strftime('%Y-%m-%d %Hh-%Mm-%Ss')
        response['Content-Disposition'] = f'attachment; filename=gsheet-{_time}.csv'
        writer = csv.writer(response)
        if keys:
            writer.writerow(keys)
        for row in rows:
            output.append(row)
        writer.writerows(output)
        return response
