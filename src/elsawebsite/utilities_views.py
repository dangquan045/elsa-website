import datetime
import json
import logging
import requests
import urllib
import csv
import hashlib
import uuid
import base64
import pytz
import re

from api.models import FreeVoucher
from dhl import utils as dhl
from .utils import fpt, giaohang, zoho
from django.views import View
from django.shortcuts import (redirect, render)
from django.http import (HttpResponse, HttpResponseRedirect)
from django.utils import timezone, translation
from django.utils.http import is_safe_url
from django.conf import settings
from zohoelsa.models import Token, Leads
from elsawebsite.utils import (
    MappingURLWeb, get_zoho_token, refresh_token, get_lead_by_lead_id,
    set_vi_language)

logger = logging.getLogger('logdna')


class Logit(View):
    def post(self, request):
        message = request.POST.get('message', '')
        level = request.POST.get('level', 'info')
        if level == "critical":
            logger.critical(message)
        elif level == "error":
            logger.error(message)
        elif level == "warn":
            logger.warn(message)
        elif level == "info":
            logger.info(message)
        elif level == "debug":
            logger.debug(message)
        else:
            logger.debug("No valid combination passed in")
        return HttpResponse(json.dumps({'message': message}), content_type='application/json')


class TestZoho(View):

    def get(self, request):
        return render(request, 'vn/pay_now_payment.html')


class GiaoHang(View):
    """
    To request logistic party
    """

    def get_client_info(self, record_id):
        return zoho.get_client_info(record_id)

    def post_to_giaohang(self, client_info, record_id):
        return giaohang.giaohang_driver(client_info, record_id)

    def post_to_dhl(self, client_info, record_id):
        return dhl.dhl_driver(client_info, record_id)

    def get(self, request):
        return render(request, 'vn/giaohang.html')

    def post(self, request):
        fail_records = {}
        status = "Success"
        labels = []

        shipment_company = request.POST.get('shipping_company')
        if not shipment_company:
            status = 'Fail'
            labels = []
            fail_records = {}
            return render(request, 'vn/giaohang.html', {"status": status, "msg": fail_records, "error": status, "labels": labels})
        records = request.POST.get('record_id')
        record_ids = records.split(",")
        # strip white space
        record_ids = [_id.strip() for _id in record_ids]

        temp_client_infor = {}
        for record_id in record_ids:
            temp_client_infor[record_id] = self.get_client_info(record_id)

        for record_id, client_info in temp_client_infor.items():
            if client_info:
                try:
                    if shipment_company == 'ghtk':
                        shipment_status, status, error = self.post_to_giaohang(
                            client_info, record_id)
                        fail_records[record_id] = error
                    elif shipment_company == 'dhl':
                        shipment_status, label_content, status, error = self.post_to_dhl(
                            client_info, record_id)
                        labels.append(label_content)
                except Exception as e:
                    status = "Fail"
                    error = str(e)
                    fail_records[record_id] = error
            else:
                status = "Fail"
                fail_records[record_id] = 'Không lấy được thông tin hoặc đơn hàng không tồn tại trong CRM'

        return render(request, 'vn/giaohang.html', {"status": status, "msg": fail_records, "error": status, "labels": labels})


class UpdateShipment(View):
    """
    Receive status update from giaohangtietkiem
    """

    def get(self, request):
        return render(request, 'vn/giaohang.html')

    @staticmethod
    def update_sms_delivery_status(order_id, shipment_status, shipment_status_sms_code):
        fpt.update_sms_delivery_status(
            order_id, shipment_status, shipment_status_sms_code)

    def update_zoho(self, record_id, status, reason=''):
        zoho.update_shipment_status(record_id, status, reason=reason)

    # def test(self):
    # 	status_code = str(21)
    # 	record_id = '3360854000046929627'
    # 	print("GHTK status code: %s record_id: %s" % (status_code, record_id))
    #
    # 	status = giaohang.ghtk_delivery_status.get(status_code, "Undetermined")
    # 	print("GHTK update status: %s" % status)
    # 	zoho.update_shipment_status(record_id, status, reason='Hoc vien khong nhan hang')

    def post(self, request):
        try:
            status_code = str(int(request.POST.get('status_id')))
            record_id = request.POST.get('partner_id')
            logger.info("GHTK status code: %s record_id: %s" %
                        (status_code, record_id))

            status = giaohang.ghtk_delivery_status.get(
                status_code, "Undetermined")
            logger.info("GHTK update status: %s" % status)
            self.update_zoho(record_id, status,
                             reason=request.POST.get('reason'))
            self.update_sms_delivery_status(record_id, status_code,
                                            giaohang.ghtk_delivery_status_sms_code.get(status_code, status))
            return render(request, 'vn/giaohang.html')
        except Exception as e:
            logger.error("Update Shipment error: ", e)
            return HttpResponse(status=500)


class Zoho(View):
    def get(self, request):
        return render(request, 'vn/giaohang.html')

    def post(self, request):
        record_id = request.POST.get('record_id')
        street = request.POST.get('Street')
        zoho.update_lead_street(record_id, street)
        return render(request, 'vn/pay_now_payment.html')


class Statistics(View):
    def get(self, request):
        return render(request, 'crm/login.html')

    def post(self, request):
        email = request.POST.get('email', '')
        password = request.POST.get('password', '')
        if email == settings.CRM_LOGIN_EMAIL and password == settings.CRM_LOGIN_PASSWORD:
            return render(request, 'crm/statistics.html')
        else:
            return render(request, 'crm/login.html')


class ChechLead(View):

    def get(self, request):
        return render(request, 'crm/login.html')

    def post(self, request):
        email = request.POST.get('email', '')
        password = request.POST.get('password', '')
        if email == settings.TELESALE_LOGIN_EMAIL and password == settings.TELESALE_LOGIN_PASSWORD:
            return render(request, 'crm/check-lead.html')
        else:
            return render(request, 'crm/login.html')


class AjaxFilters(View):
    @staticmethod
    def _export_csv(leads):
        output = []
        response = HttpResponse(content_type='text/csv')
        writer = csv.writer(response)
        writer.writerow(['Membership', 'Name', 'Phone', 'Email', 'Lead source',
                         'Address', 'CRMID', 'UTM source', 'UTM campaign',
                         'Facebook adset', 'Created'])
        for lead in leads:
            output.append([lead.membership,
                           lead.name, lead.phone,
                           lead.email, lead.lead_source,
                           lead.address, lead.CRMID,
                           lead.utm_source, lead.utm_campaign,
                           lead.facebook_adset, lead.created])
        writer.writerows(output)
        return response

    def get(self, request):
        phone = request.GET.get('phone', '')
        facebook_adset = request.GET.get('facebook_adset', '')
        lead_source = request.GET.get('lead_source', '')
        start_date = request.GET.get('start_date')
        end_date = request.GET.get('end_date')
        time_zone = request.GET.get('time_zone', 'Asia/Ho_Chi_Minh')
        type = request.GET.get('type_filter', 'json')
        try:
            date_time_obj = datetime.datetime.strptime(start_date, '%m/%d/%Y')
            created = date_time_obj
            end_date_time_obj = datetime.datetime.strptime(
                end_date, '%m/%d/%Y')
            end_date = end_date_time_obj
        except Exception as e:
            created = timezone.now()
            end_date = timezone.now()

        tz = pytz.timezone(time_zone)
        created = timezone.make_aware(created, tz)
        end_date = timezone.make_aware(end_date, tz)
        leads = Leads.objects.filter(phone__contains=phone,
                                     facebook_adset__contains=facebook_adset,
                                     utm_source__contains=lead_source,
                                     created__range=(created, end_date)).order_by('-created').all()
        if type == 'json':
            dataLists = []
            for lead in leads:
                row = {}
                row[0] = lead.membership
                row[1] = lead.name
                row[2] = lead.phone
                row[3] = lead.email
                row[4] = lead.lead_source
                row[5] = lead.address
                row[6] = lead.CRMID
                row[7] = lead.utm_source
                row[8] = lead.utm_campaign
                row[9] = lead.facebook_adset
                row[10] = lead.created.strftime("%d/%m/%Y %H:%M %p")
                row[11] = '<a href="/payment-lead/%s" target="_blank">Link Payment</a>' % lead.CRMID
                dataLists.append(row)

            return HttpResponse(json.dumps({'data': dataLists}), content_type='application/json')
        else:
            return self._export_csv(leads)


class RedirectWebView(View):

    def switch_url(self, type_lang, path):
        redirect_url = '/'
        if 'vi' in path:
            if type_lang in ['ja', 'en']:
                redirect_url = MappingURLWeb(type_lang, path).get_url_en()
            else:
                redirect_url = MappingURLWeb(type_lang, path).get_url_vi()
        else:
            if type_lang in ['ja', 'en']:
                if 'en' in path:
                    redirect_url = path.replace('en', 'ja')
                else:
                    redirect_url = path.replace('ja', 'en')
            if type_lang == 'vi':
                redirect_url = MappingURLWeb(type_lang, path).get_url_vi()

        return redirect_url

    def post(self, request):
        request_path = request.POST.get('request_path')
        language_select = request.POST.get('language')

        get_method = self.switch_url(language_select, request_path)
        return redirect(get_method)


class LandingCovid19View(View):
    up_image = True
    save_image = False
    captcha = True
    captcha_server = False
    _model = ''
    _template = 'pages/covid19.html'

    def get(self, request):
        context = {
            'up_image': self.up_image,
            'captcha': self.captcha,
        }
        return render(request, self._template, context)

    def post(self, request):
        try:
            data = json.loads(request.body.decode('utf-8'))
        except Exception as e:
            logger.warning(f"LandingCovid19View: can't decode body, use POST {request.POST.dict()}")
            data = request.POST.dict()

        if not data:
            logger.warning('LandingCovid19View :: No data found')
            return HttpResponse(json.dumps(
                {'messages': "Thiếu thông tin", 'error': True}), content_type='application/json', status=400)

        # get google captcha
        if self.captcha and self.captcha_server:
            CAPTCHA_URL = settings.CAPTCHA_URL
            values = {
                'secret': settings.GOOGLE_RECAPTCHA_SECRET_KEY,
                'response': data.get('g-recaptcha-response', None),
                'remoteip': request.META.get("REMOTE_ADDR", None),
            }
            captcha_response = requests.post(CAPTCHA_URL, params=values)
            result = json.loads(captcha_response.text)['success']
            if not result:
                return HttpResponse(json.dumps(
                    {'messages': "Hãy xác nhận bạn không phải robot", 'error': True}), content_type='application/json', status=400)

        try:
            name_parent = data['name']
            phone_parent = data['phone']
            address = data['address']
            email_parent = data['email']
            name_child = data['name_child']
            dob_child = data['dob_child']
            school_child = data['school_child']
            level_child = data['level_child']
            file_up = data['image']
        except Exception as e:
            logger.exception('LandingCovid19View')
            return HttpResponse(json.dumps({
                'messages': 'invaild',
                'error': True
            }), content_type='application/json', status=400)

        if (
            not name_parent or not phone_parent or not address
            or not email_parent or not name_child or not dob_child or not school_child  or not level_child
                or (self.up_image and not file_up)
        ):
            return HttpResponse(json.dumps({
                'messages': 'Thông tin không đầy đủ. Hãy điền tất cả các trường có dấu * (bắt buộc)',
                'error': True
            }), content_type='application/json', status=400)
        if self.up_image:
            try:
                base64.b64decode(file_up)
            except:
                return HttpResponse(json.dumps({
                    'messages': 'Invalid Image',
                    'error': True
                }), content_type='application/json', status=400)
        if not self.save_image:
            data['image'] = ''
        if FreeVoucher.query(phone_parent) >= 1:
            HttpResponse(json.dumps({
                'messages': 'Số điện thoại đã nhận được mã kích hoạt, không thể nhận thêm. Cảm ơn bạn!',
                'error': True
            }), content_type='application/json', status=400)
        try:
            _ = FreeVoucher.new(data)
            return HttpResponse(json.dumps({
                'messages': f'Nhắn tin theo cú pháp <strong>ELSA {_.sms_code}</strong> gửi đến 8100 bằng '
                            f'số điện thoại phụ huynh để nhận mã kích hoạt vào email/tin nhắn (500đ/ tin nhắn)',
                'error': False
            }), content_type='application/json', status=200)
        except ValueError as e:
            if str(e) == 'Invalid: phone is used':
                messages = 'Số điện thoại đã nhận được mã kích hoạt, không thể nhận thêm. Cảm ơn bạn!'
            else:
                # messages = 'Số điện thoại hoặc ảnh không đúng!'
                messages = 'Số điện thoại không đúng!'
            return HttpResponse(json.dumps({
                'messages': messages,
                'error': True
            }), content_type='application/json', status=400)
        except:
            logger.exception('LandingCovid19View')
            return HttpResponse(json.dumps({
                'messages': 'Server Error',
                'error': True
            }), content_type='application/json', status=400)


class LandingCovid19GlobalView(View):
    _template = 'pages/covid19-global.html'
    lang = 'en'
    google_form = 'https://docs.google.com/forms/d/e/1FAIpQLSc-XT5Mw5jc8CRuWif2nXigYDKN6Ckpz7MbUwFUokcSLDOLWw/viewform'

    def set_lang(self, request, lang=''):
        translation.activate(lang)
        request.session[translation.LANGUAGE_SESSION_KEY] = lang
        request.LANGUAGE_CODE = lang

    def get(self, request):
        self.set_lang(request, self.lang)
        return render(request, self._template, {'google_form': self.google_form})


class LandingCovid19IndoView(LandingCovid19GlobalView):
    lang = 'id'
    google_form = 'https://docs.google.com/forms/d/1Rl68UtXmaAdDXlshh8klGv-7n_BVdrHo6aGda-x5-CY/edit'
