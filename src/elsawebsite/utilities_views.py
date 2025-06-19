import datetime
import json
import logging
import csv
import time

import boto3
import pytz
from django.template import Template, RequestContext
from django.template.response import TemplateResponse
import requests
from dhl import utils as dhl
from .utils import fpt, giaohang, zoho, email
from django.views import View
from django.shortcuts import (redirect, render)
from django.http import HttpResponse
from django.utils import timezone
from django.conf import settings
from zohoelsa.models import Leads
from elsawebsite.utils import MappingURLWeb
from discount.models import (
    UniqueDiscountCode, DiscountCode
)

logger = logging.getLogger(__name__)


class Uploader(View):
    def get(self, request):
        context = {
            "action": settings.DIRECT_UPLOADING_URL,
            "media_link": settings.UPLOAD_MEDIA_LINK,
            "presigned_url": settings.PRESIGNED_UPLOADING_URL,
        }
        return render(request, 'authen/upload.html', context)


class MediaFiles(View):
    def get(self, request):
        marker = request.GET.get('Marker', '')
        order = request.GET.get('order', 1)
        bucket = 'elsa-curricula-media'
        prefix = '_extras_/'
        list_folder = []
        client = boto3.client(
            "s3", region_name="us-west-2",
            aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
            aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
        )
        result = client.list_objects(
            Bucket=bucket,
            Prefix=prefix,
            Delimiter='/',
            Marker=marker,
            MaxKeys=100
        )
        list_files = []
        for o in result.get('Contents'):
            if o['Size'] != 0:
                filename = o["Key"].replace('_extras_/', '')
                ext = filename.lower().rsplit('.', 1)[-1]
                if ext in ['jpg', 'jpeg']:
                    file_type = 'image'
                elif ext == 'mp3':
                    file_type = 'audio'
                elif ext == 'mp4':
                    file_type = 'video'
                else:
                    file_type = 'other'
                list_files.append({'name': filename, 'type': file_type})
        context = {
            "media_link": settings.UPLOAD_MEDIA_LINK,
            "list_files": list_files,
            "Marker": result.get('NextMarker', ''),
            "order": order
        }
        return render(request, 'authen/list_file.html', context)


class UploadWebStatic(View):
    def get(self, request):
        bucket = 'website-statics-content'
        prefix = ''
        list_folder = []
        client = boto3.client(
            "s3", region_name="us-west-2",
            aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
            aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
        )
        result = client.list_objects(Bucket=bucket, Prefix=prefix, Delimiter='/')
        for o in result.get('CommonPrefixes'):
            list_folder.append(o.get('Prefix'))

        context = {
            "media_link": 'https://d1t11jpd823i7r.cloudfront.net/',
            "folder_list": list_folder
        }
        return render(request, 'authen/upload_web.html', context)

    def post(self, request):
        print(request.POST.dict())
        upload_keys = json.loads(request.body)['files']
        print(upload_keys)
        s3 = boto3.client(
            "s3", region_name="us-west-2",
            aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
            aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
        )

        # Generate the presigned URL for put requests
        presigned_urls = []
        for upload_key in upload_keys:
            print(upload_key)
            presigned_url = s3.generate_presigned_url(
                ClientMethod='put_object',
                Params={
                    'Bucket': 'website-statics-content',
                    'Key': f'{upload_key["path"]}',
                    # 'ACL': 'public-read',
                    'ContentType': upload_key["content-type"]
                }
            )
            presigned_urls.append(presigned_url)

        # Return the presigned URL
        return HttpResponse(json.dumps(presigned_urls), content_type='application/json')



class GoogleSearch(View):
    def get(self, request):
        return render(request, 'pages/googlec7e62fe3a5ce64c9.html')


class GoogleVerify(View):
    def get(self, request):
        return render(request, 'pages/googlec54ae7914c848522.html')


class Logit(View):
    @staticmethod
    def slack_log(service, message, detail):
        if message in (
            "Failed to execute 'send' on 'WebSocket': Still in CONNECTING state.",
            "Permission denied by system",
            "Permission denied",
            "Could not start audio source",
            "Device in use",
            "null is not an object (evaluating 'that.audioContext.createMediaStreamSource')",
            "Recorder is not defined",
            "The I/O read operation failed.",
            "The request is not allowed by the user agent or the platform in the current context, possibly because the user denied permission.",
            "The object is in an invalid state.",
        ):
            return
        attachments = [{
            'title': 'Website client log',
            'color': 'danger',
            'fields': [
                {
                    "title": "Services",
                    "value": service,
                    "short": True,
                },
                {
                    "title": "Detail",
                    "value": detail,
                    "short": True,
                }
            ],
        }, {
            'color': 'danger',
            'text': message,
            'link_names': True,
            'ts': time.time(),
        }]
        data = {
            'payload': json.dumps({'main_text': message, 'attachments': attachments}),
        }

        webhook_url = settings.LOG_SLACK_WEBHOOK_URLS['client']
        if webhook_url:
            r = requests.post(webhook_url, data=data)

    def post(self, request):
        message = request.POST.get('message', '')
        detail = request.POST.get('detail', '')
        service = request.META.get('HTTP_REFERER', '')
        level = request.POST.get('level', 'info')
        if level == "critical":
            logger.critical(f'Client Log [{level}]: {message} {detail} {service}')
            self.slack_log(service, message, detail)
            email.send_mail(settings.ADMIN_MAILS, 'Client Log', f'{level}: {message} {service}', bcc_to_admins=False)
        elif level == "error":
            logger.error(f'Client Log [{level}]: {message} {detail} {service}')
            self.slack_log(service, message, detail)
            email.send_mail(settings.ADMIN_MAILS, 'Client Log', f'{level}: {message} {service}', bcc_to_admins=False)
        elif level == "warn":
            logger.warn(f'Client Log [{level}]: {message} {detail} {service}')
            self.slack_log(service, message, detail)
        elif level == "info":
            logger.info(f'Client Log [{level}]: {message} {detail} {service}')
        elif level == "debug":
            logger.debug(f'Client Log [{level}]: {message} {detail} {service}')
        else:
            logger.debug("No valid combination passed in")
        return HttpResponse(json.dumps({'message': message}), content_type='application/json')


wellcome_template = """
{% if user.is_authenticated %}
Hello {{ user.email }}
<br> Your are logged in. Now you can continue with your request.<br>
<a  class="nav-link" style="cursor:pointer;" href='/internal/logout/'>Logout</a>
{% endif %}
"""


class Welcome(View):
    def get(self, request):
        # template = Template(wellcome_template)
        # return HttpResponse(template.render(RequestContext(request)))
        return render(request, 'authen/welcome.html')


class Login(View):

    def get(self, request):
        # template = Template('You need to login before you can continue to work <br>'
        #                     '<a href="{% url "social:begin" "google-oauth2" %}">Login with google</a>')
        # return HttpResponse(template.render(RequestContext(request)))
        return render(request, 'authen/login.html')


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
        return HttpResponse(status=404)

    @staticmethod
    def update_sms_delivery_status(order_id, shipment_status, shipment_status_sms_code):
        fpt.update_sms_delivery_status(
            order_id, shipment_status, shipment_status_sms_code)

    def update_zoho(self, record_id, status, reason=''):
        zoho.update_shipment_status(record_id=record_id, delivery_status=status, reason=reason, delivery_partners='GHTK')

    # def test(self):
    # 	status_code = str(21)
    # 	record_id = '3360854000046929627'
    # 	print("GHTK status code: %s record_id: %s" % (status_code, record_id))
    #
    # 	status = giaohang.ghtk_delivery_status.get(status_code, "Undetermined")
    # 	print("GHTK update status: %s" % status)
    # 	zoho.update_shipment_status(record_id, status, reason='Hoc vien khong nhan hang')

    def post(self, request):
        logger.info(f"GHTK status code: {request.POST.dict()} {request.body}")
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

class GenerateDiscountCode(View):
    _discount = []

    @staticmethod
    def list_discount_code():
        discount = DiscountCode.objects.filter(unique = True, expire__gt = datetime.datetime.now()).all()
        return discount

    def get(self, request):
        context = {
            'discounts': []
        }

        context['discounts'] = self.list_discount_code()

        return render(request, 'crm/generate-discount-code.html', context)

    @staticmethod
    def _export_csv(discount_code):
        output = []
        response = HttpResponse(content_type='text/csv')
        writer = csv.writer(response)
        writer.writerow(['DiscountCode'])

        for code in discount_code:
            output.append([code])
        writer.writerows(output)
        return response

    def post(self, request):
        code = request.POST.get('discount_code', '')
        export = request.POST.get('export', 'off')
        quantity = request.POST.get('quantity', 1)

        context = {
            'error': False,
            'msg': '',
            'output': '',
            'discounts': self.list_discount_code()
        }
        if not code:
            context['error'] = True
            context['msg'] = 'Discount count is not exist!'
            return render(request, 'crm/generate-discount-code.html', context)

        if int(quantity) > 10 and export != 'on':
            context['error'] = True
            context['msg'] = 'Please select export excel to get all content!'
            return render(request, 'crm/generate-discount-code.html', context)

        if int(quantity) > 2000:
            context['error'] = True
            context['msg'] = 'Please set quantity <= 2000 to avoid timeout!'
            return render(request, 'crm/generate-discount-code.html', context)

        try:
            result = UniqueDiscountCode.batch_new(quantity, discount_code=code, chunk_size=100)
        except Exception as e:
            context['error'] = True
            context['msg'] = str(e)
            return render(request, 'crm/generate-discount-code.html', context)

        context['output'] = result[:10]
        if export == 'on':
            return self._export_csv(result)

        return render(request, 'crm/generate-discount-code.html', context)

