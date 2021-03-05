import csv
import random
import re
import os
import uuid
import subprocess
import time as tm
from urllib import parse

import boto3
import gspread
import ast

from boto3.dynamodb.conditions import Key
from django.http import HttpResponse
from django.shortcuts import render, redirect
from datetime import timedelta, datetime, time

from django.template import Template, RequestContext
from django.utils import timezone
from django.conf import settings
from django.views import View
from django.template.loader import get_template

from api.campaign_models import VipWaitingList, CampaignRegistration, CampaignActionType
from api.models import CodID, get_model, Gsheet, FreeVoucherPhoneLimit, ChatbotLead
from discount.models import UniqueDiscountCode
from elsawebsite import utils
from elsawebsite.discount_plan import DiscountSecond, DiscountFirst
from elsawebsite.payment_views import NewPayPal
from elsawebsite.utils import fpt, voucher_util, payment_portal, zoho_helpers
from elsawebsite.utils.affiliate_tracking import Affiliate
from elsawebsite.utils.gsheet import GsheetWriter
# from zohoelsa.models import Leads
from api.config import voucher_json, prices, discount
from helper import profile as pf
from elsawebsite.utils import (
    send_to_fpt_cod, Shipment,
    zoho, s3, email
)
from api.models import (
    LCProvinceModel,
    LCDistrictModel, LCWardModel
)
from elsawebsite.utils.throttling import real_ip
from elsawebsite.baseviews import BasePaymentViewVN, MultiMembership, BaseView

from third_parties.hubspot_tool import HubSpotTool
from third_parties.hubspot_tool.exceptions import DuplicateDataError

from django.core.paginator import Paginator, EmptyPage, PageNotAnInteger
import hashlib
import json
import logging
import requests
from elsawebsite.elsa_dw.facebook.ads.postback_events import postback_data_to_facebook_pixels
from zohoelsa.models import LeadsGlobal
PAYPAL_METHOD = settings.PAYPAL_METHOD
logger = logging.getLogger(__name__)


class SmsService(BasePaymentViewVN):
    def check_hash(
            self,
            hash_param,
            membership_param,
            phone_param,
            content_sms):
        m = hashlib.sha256()
        m.update(bytes(phone_param, 'utf-8'))
        m.update(bytes(content_sms, 'utf-8'))
        m.update(bytes(membership_param, 'utf-8'))
        m.update(bytes("elsafpt", 'utf-8'))
        print(m.hexdigest())
        if hash_param == m.hexdigest():
            return True
        return False

    def check_membership(self, membership_param):
        memberships = prices.keys()
        if membership_param in memberships:
            return True
        return False

    def check_phone(self, phone_param):
        if len(phone_param) <= 11:
            return True
        return False

    @staticmethod
    def equal(phone_sms, phone_db):
        tmp = phone_sms[-9:]
        if tmp != phone_db[-len(tmp):]:
            return False
        return True


class HealthChecker(View):
    @staticmethod
    def notify(url_path, status_code, message):
        # pandora
        webhook_url = 'https://hooks.slack.com/services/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'
        # construct slack attachment detail fields
        attachments = [
            {
                'title': 'Website Health Checker',
                'color': 'danger',
                'fields': [
                    {
                        "title": "Services",
                        "value": url_path,
                        "short": True,
                    },
                    {
                        "title": "Status Code",
                        "value": status_code,
                        "short": True,
                    }
                ],
            },

        ]
        attachments.append({
            'color': 'danger',
            'text': message + '\n @Khoa @Linh Luong  @louis (Hung Vu) @Duc Tran @Hong Tran @MinhPN',
            'ts': tm.time(),
        })
        # construct main text

        data = {
            'payload': json.dumps({'text': '----------------', 'attachments': attachments}),
        }
        r = requests.post(webhook_url, data=data)
        pass

    def get(self, request):
        try:
            lpr = subprocess.Popen(
                ['curl', '-s', '-o', '/dev/null', '-w', '"%{http_code}"',
                 'https://elsaspeak.com/vn'],
                shell=False, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            res = lpr.communicate()
            res = res[0].decode()
            if res not in ('"200"', '"302"'):
                self.notify('https://elsaspeak.com/vn', res,
                            ':scream: Các anh dev đẹp giai ơi, '
                            'em không vào dc https://elsaspeak.com/vn')
                return HttpResponse(json.dumps({
                    'job': 'finish 1',
                }), content_type='application/json', status=200)

            lpr = subprocess.Popen(
                ['curl', '-s', '-o', '/dev/null', '-w', '"%{http_code}"',
                 '-d', '"name=DEV TEST&phone=0814538798&email=hung.vu@elsanow.io&membership=lifetime_membership"',
                 '-X', 'POST', 'https://elsaspeak.com/payment/new-payment',
                 ]
                , shell=False, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            res = lpr.communicate()[0].decode()
            if res not in ('"200"', '"302"'):
                self.notify('https://elsaspeak.com/payment/new-payment', res,
                            ':scream: Các anh dev đẹp giai ơi, em không submit dc form')
                return HttpResponse(json.dumps({
                    'job': 'finish 2',
                }), content_type='application/json', status=200)
            self.notify('Website', '200', 'Website có vẻ vẫn ổn đó các anh giai.:beers:')
            return HttpResponse(json.dumps({
                'job': 'finish 3',
            }), content_type='application/json', status=200)
        except:
            self.notify('Website', 500, ':scream: Unknown')
            logger.exception('Health checker')
            return HttpResponse(json.dumps({
                'job': 'finish 4',
            }), content_type='application/json', status=200)


class ZohoCODStageChange(SmsService):
    """
    Update sms payment status whenever Stage change
    """
    @staticmethod
    def update_by_create_api(deal_id, shipment_object=None):
        name, email, phone, membership, crm_id, stage = zoho.get_data_from_deal(deal_id)
        logger.info('ZohoCODStageChange')
        order_id = fpt.send_to_fpt_cod(name, email, phone, membership, deal_id, stage, shipment_object=shipment_object)
        if order_id:
            return order_id
        else:
            raise ValueError('create order fail, check send_to_fpt_cod')

    def update_sms(self, deal_id, payment_status):
        """
        public static function getOptionPaymentStatus(){
            return  array(
                '' => '',
                '2' => 'Hủy',
                '1' => 'Đã thanh toán',
                '0' => 'Chưa thanh toán',
            );
        }
        """
        order_id = self.get_sms_id_from_deal_id(deal_id)
        fpt.update_sms_payment_status_api(order_id, payment_status)

    @staticmethod
    def get_sms_id_from_deal_id(deal_id):
        t = None
        try:
            # Method 1: get from shipment table
            t = Shipment.objects.get(dhl_id="VNBWA" + deal_id)
            if not t.fpt_sms_order_id:
                logger.warning(f'sms not bind with shipment {deal_id}')
                raise ValueError(f'sms not bind with shipment {deal_id}')
            return t.fpt_sms_order_id
        except:
            # Method 2: using sms api
            return ZohoCODStageChange.update_by_create_api(deal_id, shipment_object=t)

    @pf.run_async_in_thread
    def postback(self, deal_id):
        deal_info = zoho.get_deal_from_deal_zoho(deal_id)
        if deal_info:
            name, deal_email, phone, membership, crm_id, stage = zoho.extract_deal_info_for_sms(deal_id, deal_info)
            lead_source, amount, currency, _vl, lead_id = zoho.extract_deal_info_for_tracking(deal_info)
            web_tracking_lead_source = ''
            if lead_id:
                web_tracking_lead_source = self.get_web_tracking_lead_source(lead_id)
            if web_tracking_lead_source == 'INFACCESSTRADE':
                Affiliate.accesstrade_order_cod_close_lost(web_tracking_lead_source, lead_id, membership=membership)

    def post(self, request):
        token_hook = request.POST.get('Token-Hook', '')
        amount = request.POST.get('deal_selling_price', '')
        deal_id = request.POST.get('deal_id', '')
        package_sold = request.POST.get('deal_package_sold', '')
        stage = request.POST.get('deal_stage', '')
        voucher_code = request.POST.get("voucher_code", None)

        if token_hook != settings.WEBHOOK_ZOHO_TOKEN:
            return HttpResponse(json.dumps(
                {'msg': "invalid hash"}), content_type='application/json', status=401)
        try:
            if stage == 'Proposal/Price Quote':
                # If the stage of a deal on CRM changes from failed delivery to proposal,
                # the payment status on SMS system must change from “huy” to “chua thanh toan” immediately
                self.update_sms(deal_id, 0)
            elif stage in ['Failed Delivery', "Closed Lost"]:
                # Once the stage of a deal on CRM changes from proposal to failed delivery,
                # the payment status on SMS system must change from “chua thanh toan” to “huy” immediately.
                # and all the proccess of sending voucher code will run as usual.
                self.update_sms(deal_id, 2)
                self.postback(deal_id)
            elif stage == "Closed Won" and voucher_code and voucher_code.strip != "":
                self.update_sms(deal_id, 1)

        except:
            logger.exception(f'ZohoCODStageChange {request.POST}')
        return HttpResponse(json.dumps({'status': 200}), content_type='application/json', status=200)


class FPTGetCode(ZohoCODStageChange):
    def get_voucher(self, crm_id):
        try:
            _ = CodID.objects.get(id=crm_id)
            return _.voucher_code, _.phone
        except:
            return None, None

    def save_voucher(self, crm_id, voucher, phone):
        CodID.update_or_create(id=crm_id, voucher_code=voucher, phone=phone)

    def post(self, request):
        data = json.loads(request.body.decode('utf-8'))
        content_sms = data["content_sms"]
        hash_param = data["hash"]
        phone_param = data["phone"]
        membership_param = data["membership"]
        try:
            deal_id = data["deal_id"]
        except Exception as e:
            logger.exception(f'{phone_param} COD SMS getcode missing deal_id')
            return HttpResponse(json.dumps(
                {'msg': 'missing deal'}), content_type='application/json', status=400)

        if not self.check_hash(
                hash_param,
                membership_param,
                phone_param,
                content_sms):
            logger.warning(f'{phone_param} invalid hash')
            return HttpResponse(json.dumps(
                {"msg": "invalid hash"}), content_type='application/json', status=403)

        if not self.check_phone(phone_param):
            logger.warning(f'{phone_param} phone must be 10 digits')
            return HttpResponse(json.dumps(
                {"msg": "phone must be 10 digits"}), content_type='application/json', status=400)

        voucher, phone = self.get_voucher(deal_id)
        if voucher and phone and self.equal(phone_param, phone):
            return HttpResponse(json.dumps(
                {'voucher': voucher}), content_type='application/json', status=200)
        subprefix = 'LI'
        if membership_param == 'one_year_credit':
            subprefix = '1Y'

        elif membership_param == 'six_months_credit':
            subprefix = '6M'

        elif membership_param == 'three_months_credit':
            subprefix = '3M'

        elif membership_param == 'one_month_credit':
            subprefix = '1M'
        
        elif membership_param == 'two_years_credit':
            subprefix = '2Y'

        prefix = 'TELVI01%s' % subprefix
        quantity = 1
        discount_percent = discount[membership_param]
        discount_code = prefix
        data = zoho.get_amount_from_deal(deal_id)
        # TODO: call zoho api can fail -> retry 3 times?
        if data:
            code, amount, name, email, phone, membership, crm_id, stage = data
        else:
            logger.warning(f"Can't get deal by deal_id: {deal_id}")
            return HttpResponse(json.dumps(
                {'msg': 'deal error'}), content_type='application/json', status=400)
        if not self.equal(phone, phone_param):
            logger.warning(f"{phone_param} from sms != phone on CRM: {phone}")
            return HttpResponse(json.dumps(
                {'msg': 'incorrect phone'}), content_type='application/json', status=400)
        if code and code != 'None':
            self.save_voucher(deal_id, code, phone_param)
            return HttpResponse(json.dumps(
                {'voucher': code}), content_type='application/json', status=200)
        try:
            amt = float(amount)
        except:
            logger.warning(f'{phone_param} crm amount error {amount}')
            return HttpResponse(json.dumps(
                {'msg': 'amount error'}), content_type='application/json', status=400)
        if membership != membership_param:
            logger.warning(f"{phone_param} membership from sms: {membership_param} != membership on CRM: {membership}")
            return HttpResponse(json.dumps(
                {'msg': 'membership error'}), content_type='application/json', status=400)
        if not self.equal(phone, phone_param):
            logger.warning(f"{phone_param} from sms != phone on CRM: {phone}")
            return HttpResponse(json.dumps(
                {'msg': 'incorrect phone'}), content_type='application/json', status=400)
        voucher_dict = self.gen_voucher_list(membership, quantity, discount_percent, discount_code, amt, method='cod')
        voucher_list = self.list_from_dict(voucher_dict)
        voucher = ', '.join(voucher_list)
        self.save_voucher(deal_id, voucher, phone_param)
        self.send_email(name, email, voucher_list, discount_code, 'VN')
        self.deal_cod_close_won(deal_id, voucher_list, data, auto=True)
        # Deal COD only closed manually
        zoho.update_deal_on_zoho(deal_id, voucher_list, method='cod')
        return HttpResponse(json.dumps(
            {'voucher': voucher}), content_type='application/json', status=200)

    @pf.run_async_in_thread
    def deal_cod_close_won(self, deal_id, voucher_list=[], data={}, auto=False):
        try:
            deal_info = zoho.get_deal_from_deal_zoho(deal_id)
            if deal_info:
                discount_code = 'TELVI'
                name, deal_email, phone, membership, crm_id, stage = zoho.extract_deal_info_for_sms(deal_id, deal_info)
                lead_source, amount, currency, _vl, lead_id = zoho.extract_deal_info_for_tracking(deal_info)
                cod_partner = 'GHTK' if deal_info['Delivery_Partners'] and deal_info['Delivery_Partners'].lower() == 'ghtk' else 'DHL'
                if not voucher_list:
                    voucher_list = _vl
                if not voucher_list:
                    return
                if not auto:
                    self.update_sms(deal_id, 1)
                web_tracking_lead_source = ''
                if lead_id:
                    web_tracking_lead_source = self.get_web_tracking_lead_source(lead_id)

                self.save_payment(crm_id, lead_source, 'cod',
                                  user_info={'name': name, 'email': deal_email, 'phone': phone,
                                             'type': 'DEAL', 'country': 'VN', 'cod_partner': cod_partner},
                                  payment_info={'data': data},
                                  discount_info={'voucher': voucher_list, 'membership': membership,
                                                 'amount': self.convert_to_usd(amount, currency.lower()),
                                                 'currency': 'USD',
                                                 'discount_code': discount_code,
                                                 'price_reducing_code': '',
                                                 'vnd': amount},
                                  campaign_info={'web_tracking_lead_source': web_tracking_lead_source,
                                                 'lead_id': lead_id,
                                                 })
        except Exception as e:
            logger.exception(e)


class WebhookZoho(FPTGetCode):

    def post(self, request):
        logger.info('WebhookZoho')
        # 28/02/2020: Hung Vu
        # Stop using this webhook since sms order will be created after creating shipment order
        # But some order is not created on /giaohang but on thirdparty web -> reverted
        token_hook = request.POST.get('Token-Hook', '')
        amount = request.POST.get('amount', '')
        deal_id = request.POST.get('deal_id', '')
        package_sold = request.POST.get('package_sold', '')
        payment_method = request.POST.get('payment_method', '')
        phone = request.POST.get('phone', '')
        deal_name = request.POST.get('deal_name', '')
        email = request.POST.get('email', '')
        stage = request.POST.get('stage', '')

        if token_hook != settings.WEBHOOK_ZOHO_TOKEN:
            return HttpResponse(json.dumps(
                {'msg': "invalid hash"}), content_type='application/json', status=401)
        if payment_method != 'COD':
            return HttpResponse(json.dumps(
                {'msg': "Payment method must be COD"}), content_type='application/json', status=400)
        # memberships = MultiMembership.break_memberships(package_sold)
        # for package_sold in memberships:
        #     membership = zoho.package_sold_to_membership(package_sold)
        #     # bundle of packages -> multiple sms orders???
        #    for i in range(int(memberships[package_sold])):
        #        send_to_fpt_cod(deal_name, email, phone, membership, deal_id, stage)

        membership = zoho.package_sold_to_membership(package_sold)
        if stage.lower() == 'closed won':
            self.deal_cod_close_won(deal_id)
        if stage.lower() == 'closed lost':
            self.postback(deal_id)
            return HttpResponse(json.dumps(
                {'message': "ignored"}), content_type='application/json', status=200)
        # TODO: bundle of packages ???
        send_to_fpt_cod(deal_name, email, phone, membership, deal_id, stage)  # create new sms order
        # (if deal id existed -> ko lam gi)

        return HttpResponse(json.dumps(
            {'message': "saved to sms"}), content_type='application/json', status=200)


class SMSFreeCode(SmsService):

    @staticmethod
    def get_model(sms_code):
        return get_model(sms_code[:-8])

    @staticmethod
    def equal(phone_sms, phone_db):
        tmp = phone_sms[-9:]
        if tmp != phone_db[-len(tmp):]:
            return False
        return True

    def get_info(self, sms_code, phone):
        model = self.get_model(sms_code)
        _ = model.get(sms_code)
        if not _:
            raise ValueError('Invalid: Bad code')
        if not self.equal(_.phone, phone):
            raise ValueError('Invalid: phone is not match')

        return _

    @staticmethod
    def return_log(data, msg, status):
        logger.warning(f'SMSFreeCode fail case: data: {data} reason: {msg}')
        return HttpResponse(json.dumps(
                    {"msg": msg}), content_type='application/json', status=status)

    def post(self, request):
        logger.info(f'SMSFreeCode: {request.body}')
        try:
            data = json.loads(request.body)
            content_sms = data["content_sms"].lower()
            hash_param = data["hash"]
            phone_param = data["phone"]
            # membership_param = data.get("membership", 'three_months_credit')
            membership_param = 'three_months_credit'

            if not self.check_hash(
                    hash_param,
                    membership_param,
                    phone_param,
                    data["content_sms"]):
                # return HttpResponse(json.dumps(
                #     {"msg": "invalid hash"}), content_type='application/json', status=403)
                return self.return_log(data, "invalid hash", 403)

            if not self.check_membership(membership_param):
                # return HttpResponse(json.dumps(
                #     {"msg": "invalid membership"}), content_type='application/json', status=400)
                return self.return_log(data, "invalid membership", 400)

            if not self.check_phone(phone_param):
                # return HttpResponse(json.dumps(
                #     {"msg": "phone too long"}), content_type='application/json', status=400)
                return self.return_log(data, "phone too long", 400)

            user = self.get_info(content_sms, phone_param)
            if user.quantity >= 1:
                vouchers = user.voucher.split(', ')
                voucher = vouchers[-1] if len(vouchers) > 0 else ''
                return HttpResponse(json.dumps(
                    {'voucher': voucher}), content_type='application/json', status=200)
            # if not user.still_effective():
            #     # return HttpResponse(json.dumps(
            #     #     {"msg": "expired"}), content_type='application/json', status=400)
            #     return self.return_log(data, "expired", 400)

            model = self.get_model(content_sms)
            voucher = model.get_phone_voucher(user.phone)
            if voucher:
                return HttpResponse(json.dumps(
                    {'voucher': voucher}), content_type='application/json', status=200)

            voucher_list = self.free_voucher(membership_param, prefix=content_sms[:-8].upper())
            try:
                self.send_email(user.name, user.email, voucher_list, 'COVID SUPPORT', 'VN')
            except:
                logger.exception(f"Send email error {(user.name, user.email, voucher_list, 'COVID SUPPORT', 'VN')}")
            user.save_voucher(voucher_list[0])
            return HttpResponse(json.dumps(
                {'voucher': voucher_list[0]}), content_type='application/json', status=200)
        except Exception as e:
            logger.exception('SMSFreeCode')
            # return HttpResponse(json.dumps(
            #     {"msg": str(e)}), content_type='application/json', status=400)
            return self.return_log(request.body, str(e), 400)


class ModelFreeVoucherView(View):
    _models = get_model('covid')
    null = False
    prefix = 'VN'
    keys = ['sms_code', 'phone', 'email', 'name', 'voucher', 'created', 'submit_form']
    keys_more = ['phone', 'email', 'name', 'voucher', 'created', 'sms_number', 'utm_source', 'grade-level', 'lead_source', 'lead_source_other']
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
            created__gte = from_date,
            created__lte = to_date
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
                'grade-level': dict_submit_from['grade-level'] if dict_submit_from and 'grade-level' in dict_submit_from else '',
                'lead_source': dict_submit_from['lead_source'] if dict_submit_from and 'lead_source' in dict_submit_from else '',
                'lead_source_other': dict_submit_from['lead_source_other'] if dict_submit_from and 'lead_source_other' in dict_submit_from else '',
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
            self.keys_more = ['phone', 'email', 'name', 'voucher', 'created', 'sms_number', 'utm_source', 'grade-level', 'lead_source', 'lead_source_other']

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
                dict_to_row = {key: row.get(key, '') for key in ['phone', 'email', 'name', 'voucher', 'created', 'sms_number', 'sms_code', 'utm_source']}
                dict_to_submit = {key2: dict_submit_from.get(key2, '') for key2 in ['grade-level', 'lead_source', 'lead_source_other']}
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
    keys_more = ['phone', 'email', 'name', 'voucher', 'created', 'sms_number', 'utm_source', 'grade-level', 'lead_source', 'lead_source_other']
    prefix = 'TH'
    phone_prefix = '+66'

    def query(self):
        return self._models.objects.filter(phone__startswith=self.phone_prefix)


# Create your views here.
class ModelFreeVoucherNullThView(ModelFreeVoucherView):
    null = True
    keys = ['sms_number', 'phone', 'email', 'name', 'voucher', 'created', 'utm_source', 'submit_form']
    keys_more = ['sms_number', 'phone', 'email', 'name', 'voucher', 'created', 'utm_source', 'grade-level', 'lead_source', 'lead_source_other']
    prefix = 'TH'
    _template = 'vn/free_voucher.html'
    phone_prefix = '+66'

    def query(self):
        return self._models.objects.filter(voucher__isnull=self.null, sms_number__isnull=False, phone__startswith=self.phone_prefix)


class ModelFreeVoucherJaView(ModelFreeVoucherThView):
    phone_prefix = '+81'


class ModelFreeVoucherNullJaView(ModelFreeVoucherNullThView):
    phone_prefix = '+81'


class ModelFreeVoucherAllView(ModelFreeVoucherView):
    _models = get_model('covallv')


# class LeadToDealView(View):
#
#     def post(self, request):
#         logger.info(
#             '/api/lead-to-deal :: POST {}'.format(dict(request.POST)))
#         return HttpResponse(json.dumps(
#             {'msg': 'Get deal information'}), content_type='application/json', status=200)
#
#     def process(self, request):
#         try:
#             token_hook = request.POST.get('Token-Hook', '')
#             lead_id = request.POST.get('lead_id', '')
#             deal_id = request.POST.get('deal_id', '')
#             logger.info(
#                 f'/api/lead-to-deal :: Lead id: "{lead_id}" and  Deal id: "{deal_id}" and token_hook: "{token_hook}"')
#             if token_hook != settings.WEBHOOK_ZOHO_TOKEN:
#                 logger.warning('/api/lead-to-deal :: Token hook is not exist')
#                 return HttpResponse(json.dumps(
#                     {'msg': "invalid hash"}), content_type='application/json', status=401)
#
#             if (
#                 lead_id == ''
#                 or deal_id == ''
#             ):
#                 logger.warning('/api/lead-to-deal :: Lead id or Deal id is not exist')
#                 return HttpResponse(json.dumps(
#                     {'msg': "lead id or deal id is not exist"}), content_type='application/json', status=400)
#
#             try:
#                 Leads.objects.filter(CRMID=lead_id, deal_id__isnull=True).update(deal_id=deal_id)
#             except Exception as e:
#                 logger.exception(f'/api/lead-to-deal :: Update deal id into Leads fail with lead_id: {lead_id}')
#                 return HttpResponse(json.dumps(
#                     {'msg': str(e)}), content_type='application/json', status=500)
#             logger.info('/api/lead-to-deal :: Update deal id into Leads successfully')
#             return HttpResponse(json.dumps(
#                 {'msg': 'Update dead_id successfully'}), content_type='application/json', status=200)
#         except Exception as e:
#             logger.exception('/api/lead-to-deal :: Server Error')
#             return HttpResponse(json.dumps(
#                 {'msg': str(e)}), content_type='application/json', status=500)


# class IntegrationChatBotView(View):
#
#     def post(self, request):
#         try:
#             # token_hook = request.headers.get('Token-Hook')
#             # if token_hook != settings.WEBHOOK_CHATFUEL_TOKEN:
#             #     logger.warning('/api/integration-chatbotl :: Token hook is not exist')
#             #     return HttpResponse(json.dumps(
#             #         {'msg': "invalid hash"}), content_type='application/json', status=401)
#             data = request.POST.dict()
#             if not data:
#                 try:
#                     data = json.loads(request.body.decode('utf-8'))
#                 except:
#                     logger.warning('/api/integration-chatbotl :: No data found')
#                     return HttpResponse(json.dumps(
#                         {'msg': "invalid data"}), content_type='application/json', status=400)
#             # TODO: @Tomia create crm lead here
#             lead_id = ''
#             try:
#                 ChatFuelModel.objects.create(
#                     messenger_user_id=data['messenger_user_id'],
#                     first_name=data['first_name'],
#                     last_name=data['last_name'],
#                     gender=data['gender'],
#                     phone_number=data['phone_number'],
#                     package=data['package'],
#                     label=data['label'],
#                     email=data['email'],
#                     ref=data['ref'],
#                     original_ref=data['original_ref'],
#                     timezone=data['timezone'],
#                     locale=data['locale'],
#                     source=data['source'],
#                     last_seen=data['last_seen'],
#                     signed_up=data['signed_up'],
#                     last_visited_block_name=data['last_visited_block_name'],
#                     last_visited_block_id=data['last_visited_block_id'],
#                     last_clicked_button_name=data['last_clicked_button_name'],
#                     status="New",
#                     promotion=data['promotion'],
#                     plugin=data.get('plugin', '')[:300],
#                     CRMID=lead_id
#                 )
#             except KeyError as e:
#                 msg = f'Wrong/Missing key!!!!!!!! {e}'
#                 logger.error(msg)
#                 return HttpResponse(json.dumps(
#                     {'msg': msg}), content_type='application/json', status=400)
#             except Exception as e:
#                 logger.exception('/api/integration-chatbot')
#                 return HttpResponse(json.dumps(
#                     {
#                         'msg': 'Can not save to database {}'.format(e),
#                     }), content_type='application/json', status=500)
#
#             return HttpResponse(json.dumps(
#                 {
#                     'msg': 'Success'
#                 }), content_type='application/json', status=200)
#         except Exception as e:
#             logger.exception('/api/integration-chatbot :: Server Error')
#             return HttpResponse(json.dumps(
#                 {'msg': str(e)}), content_type='application/json', status=500)


class LocationProvinceView(View):
    def get_provinces(self, country):
        list_province = LCProvinceModel.objects.filter(country_code=country)
        data = []
        for province in list_province:
            data.append({
                'id': province.id,
                'text': province.province_name
            })
        districts = LocationDistrictView().get_districts(country, data[0]['id'])
        wards = LocationWardView().get_wards(country, data[0]['id'], districts[0]['id'])
        return {
            'provinces': data,
            'districts': districts,
            'wards': wards,
        }

    def get(self, request):
        country = request.GET.get('country', 'VN')
        search = request.GET.get('search', '')
        list_province = LCProvinceModel.objects.filter(country_code=country)
        if search != '':
            list_province = list_province.filter(province_name__contains=search)
        
        if len(list_province) == 0:
            return HttpResponse(json.dumps({
                'resp': [],
                'messages': f'Not found'
            }), content_type='application/json', status=200)
        
        data = []
        for province in list_province:
            data.append({
                'id': province.id,
                'text': province.province_name
            })
        
        return HttpResponse(json.dumps({
            'resp': data,
            'messsages': 'Successfully'
        }), content_type='application/json', status=200)


class LocationDistrictView(View):
    def get_districts(self, country, province):
        list_district = LCDistrictModel.objects.filter(
            country_code=country,
            province_id=province
        )
        data = []
        for district in list_district:
            data.append({
                'id': district.id,
                'text': district.district_name
            })
        return data

    def get(self, request):
        country = request.GET.get('country', 'VN')
        province = request.GET.get('province', '1')
        search = request.GET.get('search', '')
        list_district = LCDistrictModel.objects.filter(
            country_code=country,
            province_id=province
        )
        if search != '':
            list_district = list_district.filter(district_name__contains=search)
            
        if len(list_district) == 0:
            return HttpResponse(json.dumps({
                'resp': [],
                'messages': f'Not found'
            }), content_type='application/json', status=200)
        
        data = []
        for district in list_district:
            data.append({
                'id': district.id,
                'text': district.district_name
            })
        
        return HttpResponse(json.dumps({
            'resp': data,
            'messsages': 'Successfully'
        }), content_type='application/json', status=200)


class LocationWardView(View):
    def get_wards(self, country, province, district):
        list_ward = LCWardModel.objects.filter(
            country_code=country,
            province_id=province,
            district_id=district
        )
        data = []
        for ward in list_ward:
            data.append({
                'id': ward.id,
                'text': ward.commune_name
            })
        return data

    def get(self, request):
        country = request.GET.get('country', 'VN')
        province = request.GET.get('province', '1')
        district = request.GET.get('district', '1')
        search = request.GET.get('search', '')
        list_ward = LCWardModel.objects.filter(
            country_code=country,
            province_id=province,
            district_id=district
        )
        if search != '':
            list_ward = list_ward.filter(commune_name__contains=search)

        if len(list_ward) == 0:
            return HttpResponse(json.dumps({
                'resp': [],
                'messages': f'Not found'
            }), content_type='application/json', status=200)
        
        data = []
        for ward in list_ward:
            data.append({
                'id': ward.id,
                'text': ward.commune_name
            })
        
        return HttpResponse(json.dumps({
            'resp': data,
            'messsages': 'Successfully'
        }), content_type='application/json', status=200)


class LandingPageB2BView(View):
    captcha = True
    captcha_context = {
        'GOOGLE_RECAPTCHA_SITE_KEY': settings.GOOGLE_RECAPTCHA_V2_SITE_KEY,
        'captcha': captcha
    }
    email_template_folder = 'emails/elsa-b2b'
    receiver_email = "bizdev@elsanow.io"
    email_subject = "New MQL from B2B landing page"
    base_hubspot_company_url = "https://app.hubspot.com/contacts/7353637/company/{}/"

    def check_capcha(self, request):
        if self.captcha:
            user_ip = real_ip(request)
            CAPTCHA_URL = settings.CAPTCHA_URL
            values = {
                'secret': settings.GOOGLE_RECAPTCHA_V2_SECRET_KEY,
                'response': json.loads(request.body).get(u'g-recaptcha-response', None),
                'remoteip': user_ip,
            }
            captcha_response = requests.post(CAPTCHA_URL, params=values)
            result = json.loads(captcha_response.text)['success']
            return result
        return True

    def get_referrer(self, request):
        url = request.META.get('HTTP_REFERER', '')
        return url

    def search_to_json(self, s):
        try:
            return dict(parse.parse_qsl(parse.urlsplit(s).query))
        except:
            return {}

    def post(self, request):
        request_data = request.body
        json_data = None
        try:
            json_data = json.loads(request_data)
        except json.JSONDecodeError as e:
            logger.error(str(e))
            return HttpResponse(status=400)

        if not json_data.get("email") or not json_data.get("name") or \
                not json_data.get("organization_name") or not json_data.get("phone_number"):
            json_resp = {
                "success": False,
                "error_code": "MISSING_IN_REQUEST",
                "msg": "Missing \"email\", \"name\", \"organization_name\", or \"phone_number\""
            }
            return HttpResponse(status=400, content=json.dumps(json_resp))

        if not self.check_capcha(request):
            json_resp = {
                "success": False,
                "error_code": "INVALID_CAPTCHA",
                "msg": "Invalid captcha"
            }
            return HttpResponse(status=400, content=json.dumps(json_resp))

        contact_email = json_data["email"]
        name = json_data["name"]
        organization_name = json_data["organization_name"]
        phone_number = json_data["phone_number"]
        job_title = json_data["job_title"]
        note = json_data["note"]
        submitted_time = datetime.utcnow()

        # ads params
        search = request.POST.get('search', self.get_referrer(request))
        query_dict = self.search_to_json(search)
        ads_params = ["utm_source",
                      "utm_medium",
                      "utm_campaign",
                      "utm_content",
                      "utm_term"]
        ads_kwargs = {key: query_dict.get(key, "") for key in ads_params}
        hubspot = HubSpotTool()
        company_obj = None
        try:
            company_obj = hubspot.create_new_company_and_contact(
                company_name=organization_name,
                client_email=contact_email,
                client_full_name=name,
                client_phone_number=phone_number,
                job_title=job_title,
                note=note,
                ads_kwargs=ads_kwargs,
            )
        except DuplicateDataError as e:
            json_resp = {
                "success": False,
                "error_code": "DUPLICATE_COMPANY",
                "msg": str(e)
            }
            return HttpResponse(status=400, content=json.dumps(json_resp))

        if company_obj:
            plaintext = get_template(f'{self.email_template_folder}/b2b-created-notify-en.txt')
            htmly = get_template(f'{self.email_template_folder}/b2b-created-notify-en.html')
            comany_obj_id = company_obj.id
            email_fill_dict = {
                "submission_datetime_str": submitted_time.strftime("%b %d, %Y - %H:%M %p UTC"),
                "company_name": organization_name,
                "contact_name": name,
                "job_title": job_title,
                "contact_email": contact_email,
                "contact_phone_number": phone_number,
                "note": note,
                "company_hubspot_url": self.base_hubspot_company_url.format(comany_obj_id)
            }
            text_content = plaintext.render(email_fill_dict)
            html_content = htmly.render(email_fill_dict)
            email.send_mail_v2_async(
                [ self.receiver_email ], self.email_subject, text_content, html_content
            )

        json_resp = {
            "success": True
        }
        return HttpResponse(status=200, content=json.dumps(json_resp))


class GheetCron(View):
    def get(self, request):
        logger.info('Start gsheet cronjob: re-run gsheet writing fail cases')
        rows = Gsheet.get_fail_cases()
        if len(rows) > 100:
            email.send_mail(settings.ADMIN_MAILS, 'Gsheet rerun', f'number cases: {len(rows)}')
        for row in rows[:20]:
            row.flag = True
            row.save()
            try:
                tm.sleep(1)
                func = getattr(GsheetWriter, row.function)
                func(*json.loads(row.args), **json.loads(row.kwargs))
            except gspread.exceptions.APIError as e:
                logger.exception('Gsheet Cronjob')
                return HttpResponse(json.dumps({
                    'error': str(e),
                }), content_type='application/json', status=200)
            except: # should only db error since all gsheet function is silent by decorator with exception handler
                logger.exception('Gsheet Cronjob')
                pass
        return HttpResponse(json.dumps({
            'job': 'finish',
        }), content_type='application/json', status=200)


class ClearUsingCron(View):
    def get(self, request):
        UniqueDiscountCode.clean_using_ten_mins()
        return HttpResponse(json.dumps({
            'job': 'finish',
        }), content_type='application/json', status=200)


class ClearUsingCronCOD(View):
    def get(self, request):
        UniqueDiscountCode.clean_using_three_days()
        return HttpResponse(json.dumps({
            'job': 'finish',
        }), content_type='application/json', status=200)


class DownloadFileRatio(View):
    def get(self, request):
        try:
            s3.update_data()
        except Exception as e:
            return HttpResponse(json.dumps({
            'download': f"{str(e)}",
        }), content_type='application/json', status=500)
    
        return HttpResponse(json.dumps({
            'download': 'successfully',
        }), content_type='application/json', status=200)


class DownloadFilePrice(View):
    def get(self, request):
        try:
            s3.update_price_data()
        except Exception as e:
            return HttpResponse(json.dumps({
                'download': f"{str(e)}",
            }), content_type='application/json', status=500)

        return HttpResponse(json.dumps({
            'download': 'successfully',
        }), content_type='application/json', status=200)


class GetPrice(View):
    def get(self, request):
        try:
            from elsawebsite.utils.s3 import price
            return HttpResponse(json.dumps({
                'data': price(),
            }), content_type='application/json', status=200)
        except Exception as e:
            return HttpResponse(json.dumps({
                'download': f"{str(e)}",
            }), content_type='application/json', status=500)


class PhoneVerification(BaseView):
    @staticmethod
    def send_code(phone, campaign, membership):
        sms_number = FreeVoucherPhoneLimit.get_sms_number(phone, campaign, membership)  # one number be sent sms only one time
        if not sms_number:
            sms_number = random.randint(10000, 100000)
            try:
                utils.SMS.send_sms(utils.SMS.format_vn_phone(phone), f"ELSA verification number {sms_number}")
            except:
                logger.exception('send sms error')
            FreeVoucherPhoneLimit.new(phone=phone, campaign=campaign, membership=membership, sms_number=sms_number)
        # expire_day = (datetime.datetime.now() + datetime.timedelta(days=3)).strftime('%Y%m%d')
        signature = payment_portal.PayPalTweak.sign(f"{campaign}_{sms_number}_{phone}_{membership}")
        return signature

    def gen_vouchers(self, phone, campaign, membership, discount_second=None):
        vouchers = FreeVoucherPhoneLimit.get_voucher(phone, campaign, membership)
        if not vouchers:
            vouchers = self.free_voucher(membership_param=membership,
                                         prefix=campaign,
                                         is_new=False)
            FreeVoucherPhoneLimit.save_voucher(phone=phone, campaign=campaign, membership=membership,
                                               voucher=','.join(vouchers))
            self.code_applied(discount_second)
        return vouchers

    def get(self, request):
        phone = request.GET.get('phone')
        campaign = request.GET.get('campaign')
        sms_number = request.GET.get('sms_number')
        signature = request.GET.get('signature')
        discount_second = request.GET.get('discount_second')
        membership = request.GET.get('membership')
        print(request.GET.dict())
        if sms_number and signature and campaign and phone:
            check_signature = payment_portal.PayPalTweak.sign(f"{campaign}_{sms_number}_{phone}_{membership}")
            if signature == check_signature:
                return HttpResponse(json.dumps({'vouchers': self.gen_vouchers(phone, campaign, membership,
                                                                              discount_second=discount_second)}),
                                    content_type='application/json', status=200)
            else:
                return HttpResponse(json.dumps({'error': 'Invalid data'}),
                                    content_type='application/json', status=400)
        return HttpResponse(json.dumps({'error': 'Invalid data'}),
                            content_type='application/json', status=400)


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


class VipWaittingEmailTmp(View):
    def get(self, request):
        _email = request.GET.get('email')
        link = request.GET.get('link')
        lang = request.GET.get('lang')
        # obj = VipWaitingList.get(email)
        data = {
            'email': _email,
            'link': link,
        }
        template = 'emails/campaign/vip-waiting-2020-mail.html'
        if lang == 'vi':
            template = 'emails/campaign/vip-waiting-2020-mail-vi.html'
        elif lang == 'ja':
            template = 'emails/campaign/vip-waiting-2020-mail-ja.html'
        return render(request, template, context=data)


class VipWaittingEmail(View):
    def get(self, request):
        _email = request.GET.get('email').strip().replace(' ', '+')
        link = request.GET.get('link')
        if not _email:
            return HttpResponse('Not Found!', status=404)
        email_ = parse.unquote(_email)
        obj = VipWaitingList.get(email_)
        if not obj:
            return HttpResponse('Not Found!', status=404)
        lang = obj.lang
        email_subject = "Help me become ELSA VIP!"
        if lang == 'vi':
            email_subject = "Hãy giúp mình trở thành thành viên VIP của ELSA"
        elif lang == 'ja':
            email_subject = "ELSA VIPになるのを助けてください！"

        template = 'emails/campaign/vip-waiting-2020-email.html'
        if lang == 'vi':
            template = 'emails/campaign/vip-waiting-2020-email-vi.html'
        elif lang == 'ja':
            template = 'emails/campaign/vip-waiting-2020-email-ja.html'
        data = {
            'email': _email,
            'link': link,
            'lang': obj.lang,
            'subject': email_subject,
        }
        return render(request, template, context=data)

    def post(self, request):
        _to = re.compile("[,;\s]+").split(request.POST.get('to', ''))
        _from = request.POST.get('from')
        _to.append(_from)
        to_ = [parse.unquote(_) for _ in _to]
        from_ = parse.unquote(_from)
        _subject = request.POST.get('subject')
        template = f'emails/campaign/vip-waiting-2020-mail.html'
        lang = request.POST.get('lang')
        email_subject = _subject or "Help me become ELSA VIP!"
        if lang == 'vi':
            template = f'emails/campaign/vip-waiting-2020-mail-vi.html'
            email_subject = _subject or "Hãy giúp mình trở thành thành viên VIP của ELSA"
        elif lang == 'ja':
            template = f'emails/campaign/vip-waiting-2020-mail-ja.html'
            email_subject = _subject or "ELSA VIPになるのを助けてください！"
        htmly = get_template(template)
        html_content = htmly.render({'link': request.POST.get('link')})
        plaintext = get_template(f'emails/campaign/vip-waiting-2020-mail.txt')
        text_content = plaintext.render({'link': request.POST.get('link')})
        try:
            email.send_mail_v2_user(
                from_, to_, email_subject, text_content, html_content,
                tracking_category=('VIP Waiting List Invitation',)
            )
            send = 'done'
        except:
            send = 'fail'
        lang = request.POST.get('lang', 'en')
        data = {
            'email': from_,
            'link': request.POST.get('link'),
            'send': send,
            'lang': lang,
            'subject': email_subject
        }
        template = 'emails/campaign/vip-waiting-2020-email.html'
        if lang == 'vi':
            template = 'emails/campaign/vip-waiting-2020-email-vi.html'
        elif lang == 'ja':
            template = 'emails/campaign/vip-waiting-2020-email-ja.html'
        return render(request, template, context=data)


class VipWaittingList(View):
    def validate_email(self, email):
        return False

    @pf.run_async_in_thread
    def write_dynamo_record(self, obj):
        data = {
            "back_link": obj.invite_link,
            "created_at": round(tm.time()),
            "email": obj.email,
            "ordering": obj.get_order(),
            "campaign_code": obj.campaign,
            "referral_id": obj.get_referral_id(),
            "updated_at": round(tm.time())
        }
        dynamodb = boto3.resource(
            'dynamodb',
            aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
            aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
            region_name=settings.REGION_NAME
        )
        table = dynamodb.Table(os.getenv('VIP_WAITING_TABLE'))
        response = table.put_item(Item=data, ReturnValues='ALL_OLD')
        if str(response.get('ResponseMetadata', {}).get('HTTPStatusCode')) == '200':
            return True
        return ValueError(f'Insert Fail {json.dumps(response)}')

    def get_invite_number(self, obj):
        dynamodb = boto3.resource(
            'dynamodb',
            aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
            aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
            region_name=settings.REGION_NAME
        )
        table = dynamodb.Table(os.getenv('VIP_WAITING_TABLE'))
        response = table.query(
            IndexName='email-campaign_code-index',
            KeyConditionExpression=Key('email').eq(obj.email) & Key('campaign_code').eq(obj.campaign)
        )
        # return response['Count']
        if len(response['Items']) > 0:
            return int(response['Items'][0].get('referral_count', 0)), int(response['Items'][0].get('ordering', 0))
        else:
            return 0, 0

    def get(self, request):
        template = Template('<form method="POST">'
               '<input type="email" name="email">'
               '<input type="submit" name="submit">'
               '</form>')
        return HttpResponse(template.render(RequestContext(request)))

    def post(self, request):
        _email = request.POST.get('email')
        lang = request.POST.get('lang')
        if not lang:
            url = request.META.get('HTTP_REFERER', '')
            if url:
                _ = url.split('/')
                if len(_) > 3:
                    _lang = _[3]
                    if _lang in ('en', 'vi', 'ja'):
                        lang = _lang
        if not lang:
            lang = 'en'
        email_ = parse.unquote(_email)
        _ = self.validate_email(email_)
        if _:
            return HttpResponse(json.dumps({'error': _}),
                                content_type='application/json', status=400)
        obj = VipWaitingList.get(email_)
        if not obj:
            obj, created = VipWaitingList.get_or_create(email=email_, lang=lang)
            if created:
                data = {
                    'email': parse.quote(email_),
                    'status': 'success',
                    'order': obj.get_order(),
                    'invite_number': 0,
                    'vip': False,
                    'link': obj.invite_link,
                    'need_to_invite': 5,
                    'lang': obj.lang,
                }
                if settings.ELSA_STAGE == 'staging':
                    unsubcribe = f'https://staging.elsanow.co/user/api/v1/account/campaign/{obj.get_referral_id()}/unsubscribe'
                else:
                    unsubcribe = f'https://api.elsanow.io/user/api/v1/account/campaign/{obj.get_referral_id()}/unsubscribe'
                data['unsubcribe'] = unsubcribe
                self.send_email(data)
                self.write_dynamo_record(obj)
                print('return')
                return HttpResponse(
                    json.dumps(data),
                    content_type='application/json', status=200)
        invite_number, order = self.get_invite_number(obj)
        data = {
            'email': parse.quote(email_),
            'status': 'success',
            'order': order or obj.get_order(),
            'invite_number': invite_number,
            'vip': invite_number >= 5,
            'link': obj.invite_link,
            'need_to_invite': max(0, 5-invite_number),
            'lang': lang,
            'referral_id': obj.get_referral_id()
        }
        return HttpResponse(
            json.dumps(data),
            content_type='application/json', status=200)

    def send_email(self, data):
        plaintext = get_template(f'emails/campaign/vip-waiting-2020.txt')

        email_subject = "Don't forget! FINAL STEP to secure ELSA VIP"
        template = f'emails/campaign/vip-waiting-2020.html'
        if data.get('lang') == 'vi':
            template = f'emails/campaign/vip-waiting-2020-vi.html'
            email_subject = "Đừng quên! BƯỚC CUỐI CÙNG để trở thành VIP của ELSA"
        elif data.get('lang') == 'ja':
            template = f'emails/campaign/vip-waiting-2020-ja.html'
            email_subject = "お忘れなく！ELSA VIPになるための最後のステップ"
        htmly = get_template(template)
        text_content = plaintext.render(data)
        html_content = htmly.render(data)
        email.send_mail_v2_async(
            [parse.unquote(data['email'])], email_subject, text_content, html_content,
            tracking_category=('VIP Waiting List Confirmation',)
        )


class registerCampaign(VipWaittingList):
    DATE_CAMPAIGN_START = datetime(2020, 12, 14)
    NUMBER_ENTRY_SIGNUP_APP = 20
    NUMBER_ENTRY_EACH_INVITE = 5
    REGISTER_CAMPAIGN = 'register_campaign'
    VISIT_FACEBOOK_ACTION_NAME = 'visit_facebook'
    SIGNUP_ACTION_NAME = 'signup_app_camp_time'
    INVITE_FRIEND_ACTION_NAME = 'invite_friend'
    def validate_email(self, email):
        return re.match(r"(^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$)", email)
    
    @pf.run_async_in_thread
    def write_dynamo_record(self, obj):
        data = {
            "back_link": obj.invite_link,
            "created_at": round(tm.time()),
            "email": obj.email,
            "ordering": obj.get_order(),
            "campaign_code": obj.campaign_code,
            "referral_id": obj.get_referral_id(),
            "updated_at": round(tm.time())
        }
        dynamodb = boto3.resource(
            'dynamodb',
            aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
            aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
            region_name=settings.REGION_NAME
        )
        table = dynamodb.Table(os.getenv('VIP_WAITING_TABLE'))
        response = table.put_item(Item=data, ReturnValues='ALL_OLD')
        if str(response.get('ResponseMetadata', {}).get('HTTPStatusCode')) == '200':
            return True
        return ValueError(f'Insert Fail {json.dumps(response)}')

    def get_elsa_acc_by_email(self, email):
        dynamodb = boto3.resource(
            'dynamodb',
            aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
            aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
            region_name=settings.REGION_NAME
        )
        table = dynamodb.Table(os.getenv('USER_TABLE_DYNAMO'))
        try:
            response = table.query(
                KeyConditionExpression=Key('email').eq(email),
                IndexName='email-index',
            )
            if not response['Items']:
                return None
            return response['Items']
        except Exception as ex:
            logger.exception(f'Some thing went wrong {json.dumps(response)}')
            return None

    def get_invite_friend_by_referal_id(self, obj):
        dynamodb = boto3.resource(
            'dynamodb',
            aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
            aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
            region_name=settings.REGION_NAME
        )
        table = dynamodb.Table(os.getenv('VIP_WAITING_TABLE'))
        try:
            response = table.query(
                KeyConditionExpression=Key('referral_id').eq(obj.get_referral_id()),
            )
            if not response['Items']:
                return None
            return response['Items']
        except Exception as ex:
            logger.exception(f'Some thing went wrong {json.dumps(response)}')
            return None

    def get(self, request):
        template = Template('<form method="POST">'
               '<input type="email" name="email">'
               '<input type="submit" name="submit">'
               '</form>')
        return HttpResponse(template.render(RequestContext(request)))
    def check_old_acc(self, elsa_accs):
        is_old_elsa_acc = False
        for elsa_acc in elsa_accs:
            created_date_acc = datetime.strptime(
                str(elsa_acc['created_at']), "%Y%m%d%H%M%S")
            if created_date_acc < self.DATE_CAMPAIGN_START:
                is_old_elsa_acc = True
                break
        return is_old_elsa_acc

    def post(self, request):
        _email = request.POST.get('email')
        lang = request.POST.get('lang')
        campaign_code = request.POST.get('campaign_code')
        if not lang:
            url = request.META.get('HTTP_REFERER', '')
            if url:
                _ = url.split('/')
                if len(_) > 3:
                    _lang = _[3]
                    if _lang in ('en', 'vi', 'ja'):
                        lang = _lang
        if not lang:
            lang = 'en'
        email_ = parse.unquote(_email)
        valid_email = self.validate_email(email_)
        if not valid_email:
            return HttpResponse(json.dumps({'error': 'email not valid format'}),
                                content_type='application/json', status=400)
        register = CampaignRegistration.get_by_camp_email(email_, campaign_code)
        data = {
            "email": email_,
            "lang": lang,
            "is_exist_email_elsa": False
        }
        elsa_accs = self.get_elsa_acc_by_email(email_)
        if elsa_accs and len(elsa_accs) >= 0:
            data['is_exist_email_elsa'] = True
            data['is_old_elsa_acc'] = self.check_old_acc(elsa_accs)
        if not register:
            register, created = CampaignRegistration.get_or_create(email=email_, lang=lang, campaign_code=campaign_code)
            if created:
                self.write_dynamo_record(register)
                CampaignActionType.create_action(self.REGISTER_CAMPAIGN, 1, register.id)
                if settings.ELSA_STAGE == 'staging':
                    unsubcribe = f'https://staging.elsanow.co/user/api/v1/account/campaign/{register.get_referral_id()}/unsubscribe'
                else:
                    unsubcribe = f'https://api.elsanow.io/user/api/v1/account/campaign/{register.get_referral_id()}/unsubscribe'
                data['unsubcribe'] = unsubcribe
                data['link_invite'] = register.invite_link
                if not data["is_exist_email_elsa"] or not data['is_old_elsa_acc']: # check user download and sign-up app after start_date campaign
                    data["signup_app_camp_time"] = self.NUMBER_ENTRY_SIGNUP_APP # 20 entries for download and sign-up in campaign time
                    self.send_email_confirm(data)
                return HttpResponse(
                    json.dumps(data),
                    content_type='application/json', status=200)
        else:
            data['link_invite'] = register.invite_link
            invite_activity = self.get_invite_friend_by_referal_id(register)
            detail_activities = CampaignActionType.get_by_camp_email(register.id)
            for activity in detail_activities:
                data[activity.action_name] = activity.entry_number
            if invite_activity and "referral_count" in invite_activity[0]:
                data["invite_friend"] = int(invite_activity[0]["referral_count"]) * self.NUMBER_ENTRY_EACH_INVITE
            if "signup_app_camp_time" not in data and data["is_exist_email_elsa"] and not data['is_old_elsa_acc']: # check user download and sign-up app after start_date campaign
                data["signup_app_camp_time"] = self.NUMBER_ENTRY_SIGNUP_APP
                CampaignActionType.create_action("signup_app_camp_time", self.NUMBER_ENTRY_SIGNUP_APP, register.id)
                self.send_email_signup(data)

        return HttpResponse(
                json.dumps(data),
                content_type='application/json', status=200)

    def send_email_confirm(self, data):
        plaintext = get_template(f'emails/campaign/iphone12/confirmed.txt')

        email_subject = "You have entered the iPhone free giveaway campaign by ELSA! Act now to increase your chance for FREE!"
        template = f'emails/campaign/iphone12/confirmed.html'
        if data.get('lang') == 'vi':
            template = f'emails/campaign/iphone12/confirmed-vi.html'
            email_subject = "Bạn đã đăng ký tham gia chương trình Rút thăm trúng iPhone từ ELSA! Tăng xác suất chiến thắng của bạn ngay!"
        elif data.get('lang') == 'ja':
            template = f'emails/campaign/iphone12/confirmed-ja.html'
            email_subject = "お忘れなく！ELSA VIPになるための最後のステップ"
        htmly = get_template(template)
        text_content = plaintext.render(data)
        html_content = htmly.render(data)
        email.send_mail_v2_async(
            [parse.unquote(data['email'])], email_subject, text_content, html_content,
            tracking_category=('Iphone12 List Confirmation',)
        )

    def send_email_signup(self, data):
        data['total_entries'] = self.total_entries(data)
        plaintext = get_template(f'emails/campaign/iphone12/install_signup.txt')

        email_subject = "Thank you for joining the iPhone 12 Pro giveaway!"
        template = f'emails/campaign/iphone12/install_signup.html'
        if data.get('lang') == 'vi':
            template = f'emails/campaign/iphone12/install_signup-vi.html'
            email_subject = "Cảm ơn bạn đã tham gia chương trình Rút thăm trúng thưởng iPhone 12 Pro của ELSA."
        elif data.get('lang') == 'ja':
            template = f'emails/campaign/iphone12/install_signup-ja.html'
            email_subject = "お忘れなく！ELSA VIPになるための最後のステップ"
        htmly = get_template(template)
        text_content = plaintext.render(data)
        html_content = htmly.render(data)
        email.send_mail_v2_async(
            [parse.unquote(data['email'])], email_subject, text_content, html_content,
            tracking_category=('Iphone12 install signup account',)
        )

    def total_entries(self, data):
        total_entries = 0
        if "register_campaign" in data:
            total_entries = total_entries + 1
        if "visit_facebook" in data:
            total_entries = total_entries + 1
        if "signup_app_camp_time" in data:
            total_entries = total_entries + 20
        if "invite_friend" in data:
            total_entries = total_entries + data["invite_friend"]

        return total_entries


class BonusEntry(View):
    def get(self, request):
        return None
    
    def post(self, request):
        email = request.POST.get('email')
        campaign_code = request.POST.get('campaign_code')
        action_name = request.POST.get('action_name')
        entry_number = request.POST.get('entry_number')
        register = CampaignRegistration.get_by_camp_email(email, campaign_code)
        if register:
            if not CampaignActionType.get_by_email_action_name(register.id, action_name):
                CampaignActionType.create_action(action_name, entry_number, register.id)
                data = {
                    'email': email,
                    'action_name': action_name,
                    'entry_number': entry_number
                }
                return HttpResponse(
                    json.dumps(data),
                    content_type='application/json', status=200)
            else:
                return HttpResponse(
                    f"{action_name} has exist for email: {email}",
                    content_type='application/json', status=200)
        else:
            return HttpResponse(
                json.dumps({'error': 'email not found'}),
                content_type='application/json', status=404)


class ReferralCount(View):
    def get(self, request):
        return None


class EmailInviteFriend(View):
    def get(self, request):
        _email = request.GET.get('email')
        link = request.GET.get('link')
        lang = request.GET.get('lang')
        if not _email:
            return HttpResponse('Not Found!', status=404)
        email_ = parse.unquote(_email)
        email_subject = "Win the iPhone 12 Pro for FREE"
        if lang == 'vi':
            email_subject = "Cơ hội nhận ngay 1 điện thoại iPhone 12 Pro hoàn toàn MIỄN PHÍ!"
        elif lang == 'ja':
            email_subject = "新品のiPhone 12 Proを抽選でもらっちゃおう！"

        template = 'emails/campaign/iphone12/invite_friend_template.html'
        if lang == 'vi':
            template = 'emails/campaign/iphone12/invite_friend_template-vi.html'
        elif lang == 'ja':
            template = 'emails/campaign/iphone12/invite_friend_template-ja.html'
        data = {
            'email': _email,
            'link': link,
            'lang': lang,
            'subject': email_subject,
        }
        return render(request, template, context=data)

    def post(self, request):
        _to = re.compile("[,;\s]+").split(request.POST.get('to', ''))
        _from = request.POST.get('from')
        _to.append(_from)
        to_ = [parse.unquote(_) for _ in _to]
        from_ = parse.unquote(_from)
        _subject = request.POST.get('subject')
        template = f'emails/campaign/iphone12/email_invitation.html'
        lang = request.POST.get('lang')
        email_subject = _subject or "Win the iPhone 12 Pro for FREE"
        if lang == 'vi':
            template = f'emails/campaign/iphone12/email_invitation-vi.html'
            email_subject = _subject or "Cơ hội nhận ngay 1 điện thoại iPhone 12 Pro hoàn toàn MIỄN PHÍ!"
        elif lang == 'ja':
            template = f'emails/campaign/iphone12/email_invitation-ja.html'
            email_subject = _subject or "新品のiPhone 12 Proを抽選でもらっちゃおう！"
        htmly = get_template(template)
        html_content = htmly.render({'link_invite': request.POST.get('link')})
        plaintext = get_template(f'emails/campaign/iphone12/email_invitation.txt')
        text_content = plaintext.render({'link_invite': request.POST.get('link')})
        try:
            email.send_mail_v2_user(
                from_, to_, email_subject, text_content, html_content,
                tracking_category=('IPHONE12 2020 Invitation',)
            )
            send = 'done'
        except:
            send = 'fail'
        lang = request.POST.get('lang', 'en')
        data = {
            'email': from_,
            'link': request.POST.get('link'),
            'send': send,
            'lang': lang,
            'subject': email_subject
        }
        template = 'emails/campaign/iphone12/invite_friend_template.html'
        if lang == 'vi':
            template = 'emails/campaign/iphone12/invite_friend_template-vi.html'
        elif lang == 'ja':
            template = 'emails/campaign/iphone12/invite_friend_template-ja.html'
        return render(request, template, context=data)


class EmailInviteFriendTmp(View):
    def get(self, request):
        _email = request.GET.get('email')
        link = request.GET.get('link')
        lang = request.GET.get('lang')
        data = {
            'email': _email,
            'link_invite': link,
        }
        template = 'emails/campaign/iphone12/email_invitation.html'
        if lang == 'vi':
            template = 'emails/campaign/iphone12/email_invitation-vi.html'
        elif lang == 'ja':
            template = 'emails/campaign/iphone12/email_invitation-ja.html'
        return render(request, template, context=data)


class PostbackLeadToFacebookPixels(View):

    def post(self, request):
        try:
            token_hook = request.POST.get('Token-Hook', '')
            if token_hook != settings.WEBHOOK_ZOHO_TOKEN:
                return HttpResponse(json.dumps(
                    {'msg': "invalid hash"}), content_type='application/json', status=401)

            lead_id = request.POST.get('lead_id', '')
            phone = request.POST.get('phone', '')
            lead_source = request.POST.get('lead_source', '')
            crm_status = request.POST.get('crm_status', '')
            sale_level = request.POST.get('sale_level', '')
            fbcid = request.POST.get('fbcid', None)  # non valuable
            fbpid = request.POST.get('fbpid', None)  # non valuable
            email = request.POST.get('email', '')
            fb_lead_id = request.POST.get('fb_lead_id', None)  # non valuable
            package = request.POST.get('package_sold', '')
            package = zoho.package_sold_to_membership(package)
            amount = request.POST.get('amount', '')
            payment_method = request.POST.get('payment_method', '')
            c = request.POST.get('city', None)
            city = zoho_helpers.remove_email_vietnamese_accent(c.strip()) if c else None
            user_agent = request.POST.get('user_agent', None)
            user_ip = request.POST.get('user_ip', None)

            postback_data_to_facebook_pixels(lead_id, phone, lead_source, crm_status, sale_level, fbcid, fbpid, email, fb_lead_id,
                                             package, amount, payment_method, city, user_agent, user_ip, "Lead")

            return HttpResponse(json.dumps({'msg': 'Postback Facebook Lead successfully'}),
                                content_type='application/json',
                                status=200)

        except Exception as ex:
            logger.exception("/api/postback_deal:: Server Error")
            return HttpResponse(json.dumps({'msg': str(ex)}), content_type='application/json', status=500)


class PostbackDealToFacebookPixels(View):

    def post(self, request):
        try:
            token_hook = request.POST.get('Token-Hook', '')
            if token_hook != settings.WEBHOOK_ZOHO_TOKEN:
                return HttpResponse(json.dumps(
                    {'msg': "invalid hash"}), content_type='application/json', status=401)

            deal_id = request.POST.get('deal_id', '')
            phone = request.POST.get('phone', '')
            lead_source = request.POST.get('lead_source', '')
            deal_stage = request.POST.get('deal_stage', '')
            sale_level = request.POST.get('sale_level', '')
            fbcid = request.POST.get('fbcid', None)  # non valuable
            fbpid = request.POST.get('fbpid', None)  # non valuable
            email = request.POST.get('email', '')
            fb_lead_id = request.POST.get('fb_lead_id', None)  # non valuable
            package_sold = request.POST.get('package_sold', '')
            package_sold = zoho.package_sold_to_membership(package_sold)
            amount = request.POST.get('amount', '')
            payment_method = request.POST.get('payment_method', '')
            c = request.POST.get('city', None)
            city = zoho_helpers.remove_email_vietnamese_accent(c.strip()) if c else None
            user_agent = request.POST.get('user_agent', None)
            user_ip = request.POST.get('user_ip', None)

            postback_data_to_facebook_pixels(deal_id, phone, lead_source, deal_stage, sale_level, fbcid, fbpid, email, fb_lead_id,
                                             package_sold, amount, payment_method, city, user_agent, user_ip, "Deal")

            return HttpResponse(json.dumps({'msg': 'Postback Facebook Deal successfully'}),
                                content_type='application/json', status=200)

        except Exception as ex:
            logger.exception("/api/postback_deal:: Server Error")
            return HttpResponse(json.dumps({'msg': str(ex)}), content_type='application/json', status=500)


class FailedDealNotification(View):

    def post(self, request):
        try:
            token_hook = request.POST.get('Token-Hook', '')
            if token_hook != settings.WEBHOOK_ZOHO_TOKEN:
                return HttpResponse(json.dumps(
                    {'msg': "invalid hash"}), content_type='application/json', status=401)

            deal_id = request.POST.get('deal_id', '')
            phone = request.POST.get('phone', '')
            zoho.search_failed_deal(phone=phone, deal_id=deal_id)

            return HttpResponse(json.dumps({'msg': 'Send notification successfully'}),
                                content_type='application/json', status=200)

        except Exception as ex:
            logger.exception("/api/failed_deal_notify:: Server Error")
            return HttpResponse(json.dumps({'msg': str(ex)}), content_type='application/json', status=500)


class CloneDealFromDealLost(View):

    def post(self, request):
        try:
            token_hook = request.POST.get('Token-Hook', '')
            if token_hook != settings.WEBHOOK_ZOHO_TOKEN:
                return HttpResponse(json.dumps(
                    {'msg': "invalid hash"}), content_type='application/json', status=401)

            deal_id = request.POST.get('deal_id', '')
            logger.info(f"clone_deal_from_deal_lost:: Processing deal_id {deal_id}")
            new_deal_id = zoho.clone_deal_from_deal(in_deal_id=deal_id)

            return HttpResponse(json.dumps({'msg': 'Clone new deal successfully',
                                            'new_deal_id': new_deal_id}),
                                content_type='application/json', status=200)

        except Exception as ex:
            logger.exception(f"/api/clone_deal_from_deal_lost:: Server Error. Cause {str(ex)}")
            return HttpResponse(json.dumps({'msg': str(ex)}), content_type='application/json', status=500)


class CheckPaypal(NewPayPal):
    id_form = '<h3>Input New Paypal Transaction ID</h3>' \
              '<form method="GET">' \
              '<input type="text" name="transaction_id">' \
              '<input type="submit" name="submit">' \
              '</form>'
    post_form = '' \
                '<form method="POST" style="border: solid; padding: 15px; width: 45vw; float: left;">' \
                '<input hidden type="text" name="transaction_id" value="{transaction_id}">' \
                '<p>Item No (example: INFID-ELSASPEAK-PAYPAL_NONZOHO-28ecf...bbb_paypal_b6ef)</p>' \
                '<input type="text" name="item_no">' \
                '<p>Customer email:</p>' \
                '<input type="text" name="customer_email">' \
                '<br><input type="submit" name="submit">' \
                '<p>Optional:</p>' \
                '<p>Customer name</p>' \
                '<input type="text" name="customer_name">' \
                '<p>Customer country (example: VN/ID/TH)</p>' \
                '<input type="text" name="customer_country">' \
                '</form>' \
                '<img src="https://elsaspeak.com/wp-content/uploads/2021/03/paypal_example.png"  style="width: 45vw; float: right;">'

    def get_paypal_data(self, tx):
        url = settings.PAYPAL_URL
        identity_token = settings.PAYPAL_IDENTITY_TOKEN
        body = {"cmd": "_notify-synch", "tx": tx, "at": identity_token}
        paypal_response = requests.post(url, body)

        fields = paypal_response.text.split('\n')
        transaction_status = fields[0]
        if transaction_status == 'SUCCESS':
            transaction_fields = dict()
            for field in fields[1:(len(fields) - 1)]:
                details = field.split('=')
                transaction_fields[details[0]] = details[1]
            return transaction_fields
        return {}

    def get(self, request):
        transaction_id = request.GET.get('transaction_id')
        if not transaction_id:
            template = Template(self.id_form)
            return HttpResponse(template.render(RequestContext(request)))
        else:
            tx = transaction_id
            try:
                voucher = voucher_util.get_voucher_list(tx)
                if voucher:
                    template = Template(f'<h3>{tx}: Voucher Generated: {voucher}</h3>'
                                        f'{self.id_form}')
                    return HttpResponse(template.render(RequestContext(request)))
            except:
                pass
            paypal_data = self.get_paypal_data(tx)
            api = 'https://elsaspeak.com/payment/paypal1'
            cc = paypal_data.get('mc_currency')
            try:
                amt = paypal_data["mc_gross"]
                item_name = str(paypal_data.get('item_name', paypal_data.get('item_name1', '')))
                item_number = str(paypal_data.get('item_number', paypal_data.get('item_number1', '')))
                if paypal_data.get("custom"):
                    link = f'{api}?amt={amt}&cc={cc}&cm={paypal_data["custom"]}&item_name={item_name}&item_number={item_number}&st=Completed&tx={tx}'
                else:
                    link = f'{api}?amt={amt}&cc={cc}&item_name={item_name}&item_number={item_number}&st=Completed&tx={tx}'
                return redirect(link)
            except Exception as e:
                template = Template(f'{self.id_form}'
                                    f'<hr>'
                                    f'<h3 style="color: red;">{tx}: Sorry, we can not find the data for this transaction</h3>'
                                    f'<p><b>If her payment was successful</b> please input more information to rerun the case:</p>'
                                    f'{self.post_form.format(transaction_id=transaction_id)}'
                                   )
                return HttpResponse(template.render(RequestContext(request)))

    def post(self, request):
        # https://elsaspeak.com/payment/paypal-fix?
        # api_key=sdasdgfdsgsgsgsfwefggggrg&
        # amt=85.81&
        # tx=18V17096G58696925&
        # name=%20Son&
        # phone=5303026971&
        # customer_email=sonnguyen0603@gmail.com&
        # crm_id=%203360854000096990422&
        # crm_type=DEAL&
        # customer_country=VN&
        # discount_code=WEBVIPRO&
        # currency=USD&
        # membership=lifetime_membership&
        # lead_source=HomePage
        try:
            tx = request.POST['transaction_id']
            item_number = request.POST['item_no']
            customer_email = request.POST['customer_email']
        except KeyError as e:
            return HttpResponse(f'Missing {e}', status=400)
        # Option field
        customer_name = request.POST.get('name', '')
        customer_country = request.POST.get('customer_country', '').upper()
        page_template = self.get_template(customer_country)
        quantity = 1
        device = ''
        # ------------------------------------------------------------------------------------
        order_no = item_number.split('-ELSASPEAK-')[-1]
        crm_id, session = payment_portal.PayPalTweak.get_user_info(order_no)
        try:
            membership, phone, _email, discount_code, price_reducing_code, _type, name, amt, currency, lead_source = \
                payment_portal.PayooTweak.break_info(session)
            amt = float(amt)
        except:
            reason = 'Wrong Item No (example: INFID-ELSASPEAK-PAYPAL_NONZOHO-28ecf710-c914-4985-8649-ac9a047a0bbb_paypal_b6ef)'
            return self.fail_case(request, reason)
        discount_code = discount_code.split(',')[0]
        if price_reducing_code:
            usd_amount = self.convert_to_usd(amt, currency)
            prefix = discount_code
            discount_second = DiscountSecond(price_reducing_code, used=True, membership=membership,
                                             method='paypal', price=usd_amount, prefix=prefix, lead_source=lead_source)
            if not discount_second.check_price(amt, discount_code, currency, membership):
                reason = 'Price is not correct'
                return self.fail_case(request, reason)
        # ------------------------------------------------------------------------------------
        payment_info = {
            'data': {
                'mc_gross': amt,
                'payment_status': 'Completed',
                'quantity': quantity,
                'payer_email': customer_email,
                'txn_id': tx,
                'last_name': customer_name,
                'item_name': membership,
                'discount': '0.00',
                'mc_currency': currency,
                'item_number': item_number,
                'residence_country': customer_country,
                'payment_gross': amt,
            }
        }
        method = PAYPAL_METHOD
        voucher_list = self.success_payment(tx, crm_id, _type, customer_name, customer_country, customer_email, phone,
                                 lead_source, discount_code, price_reducing_code, membership, quantity,
                                 amt, currency,
                                 device, method, payment_info)
        # ------------------------------------------------------------------------------------
        data_lead_global = {}
        query_dict = {}
        try:
            if lead_source == 'AFF':
                try:
                    discount_price, list_price = DiscountFirst(discount_code, currency).get_price_info(amt, membership)
                except:
                    discount_price, list_price = 0, 0
                self.update_lead_global(membership, crm_id, tx, payment_info['data'], discount_price, list_price,
                                        price_reducing_code, voucher_list)

                # filter data lead from crm_id
                try:
                    lead_by_crm = LeadsGlobal.objects.filter(crm_id=crm_id).get()
                    if lead_by_crm and lead_by_crm.data:
                        data_lead_global = lead_by_crm.data
                except Exception as e:
                    logger.warning(f"get LeadsGlobal by crm is not found {str(e)}")
                    pass
            else:
                try:
                    tracking_data = self.get_web_tracking_data(crm_id)
                    logger.info(f'query_dict {tracking_data} {crm_id}')
                    if tracking_data and tracking_data.get('query_dict'):
                        query_dict = tracking_data.get('query_dict')
                except Exception as e:
                    logger.warning(f"get get_web_tracking_data {str(e)}")
                    pass
        except:
            logger.exception('Check global')
        # ------------------------------------------------------------------------------------
        return render(request, page_template,
                      {"voucher_list": voucher_list,
                       "customer_email": customer_email, 'name': name, 'discount_code': discount_code,
                       'method': 'paypal',
                       'lead_source': lead_source, 'transaction_id': tx, 'amount': amt, 'currency': currency.upper(),
                       'data_lead_global': data_lead_global, 'query_dict': query_dict})

    def fail_case(self, request, reason):
        tx = request.POST['transaction_id']
        template = Template(f'{self.id_form}'
                            f'<hr>'
                            f'<p>{reason}</p>'
                            f'{self.post_form.format(transaction_id=tx)}'
                            )
        return HttpResponse(template.render(RequestContext(request)))
