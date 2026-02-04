import json
import logging
import re
import uuid
from datetime import timedelta

import requests
from django.conf import settings
from django.db import models
from django.http import HttpResponse
from django.views import View

from elsawebsite.payment.vietnam_payment import BasePaymentMultiVN
from elsawebsite.utils import email
from .models import ElsaModel
from .views_report import BaseListView
from elsawebsite.utils.payment_portal import encrypt_order_email_md5

logger = logging.getLogger(__name__)
FUNDIIN_DOMAIN = settings.FUNDIIN_DOMAIN
BRAND_NAME = settings.FUNDIIN_BRAND_NAME
PRIVATECODE = settings.FUNDIIN_PRIVATECODE
SHOP_ID = settings.FUNDIIN_SHOP_ID
STATUS = {
    1: 'Fundiin đã tiếp nhận đơn hàng',
    2: 'Chờ thanh toán',
    3: 'Thanh toán thành công',
    4: 'Chờ thanh toán tại quầy',
    5: 'Chờ xác nhận TT',
    6: 'Từ chối đơn hàng',
}


class FundiinOrder(ElsaModel):
    unique_fields = ['order_id']
    order_id = models.CharField(max_length=100, unique=True)
    crm_id = models.CharField(max_length=100)
    type = models.CharField(max_length=10)
    name = models.CharField(max_length=100)
    email = models.CharField(max_length=160)
    phone = models.CharField(max_length=20)
    voucher = models.CharField(null=True, max_length=300)  # ELSA activation code
    membership = models.CharField(max_length=300)
    discount_code = models.CharField(max_length=100)
    lead_source = models.CharField(null=True, max_length=160)
    second_discount_code = models.CharField(null=True, max_length=100)
    price = models.FloatField()
    tag = models.CharField(null=True, max_length=100)
    payment_status = models.IntegerField(default=0)
    payment_status_meaning = models.CharField(null=True, max_length=100)

    @classmethod
    def get(cls, order_id):
        return cls._get_one(order_id=order_id)

    @classmethod
    def get_data(cls, order_id):
        try:
            _order = cls._get_one(order_id=order_id)
            return _order.data
        except:
            return None

    @staticmethod
    def create_new_id(crm_id):
        return f'{crm_id}_fundiin_{str(uuid.uuid4())[:8]}'

    @classmethod
    def new(cls, **kwargs):
        order_id = cls.create_new_id(kwargs['crm_id'])
        kwargs['order_id'] = order_id
        fields = ['order_id', 'crm_id', 'type', 'name', 'email', 'phone', 'membership',
                  'discount_code', 'second_discount_code', 'price', 'lead_source']
        return cls._new(fields, **kwargs)

    @classmethod
    def update_status(cls, order_id, payment_status):
        no_rows_affected = cls.objects.filter(order_id=order_id).update(
            payment_status=payment_status,
            payment_status_meaning=STATUS.get(payment_status, ''))
        return no_rows_affected

    @classmethod
    def update_tag(cls, order_id, tags):
        if type(tags) in (list, tuple):
            tag = ','.join(tags)
        else:
            tag = str(tags)
        no_rows_affected = cls.objects.filter(order_id=order_id).update(tag=tag)
        return no_rows_affected

    def get_detail(self):
        return {
            "code": 1,
            "message": "Thành Công",
            "order_id": self.order_id,
            "recipient_phone": self.phone,
            "recipient_name": self.name,
            "shipping_address": "",
            "total_price_product_items": self.price,
            "created_at": (self.created + timedelta(hours=7)).strftime("%Y-%m-%dT%H:%M:%S"),
            "payment_gateway": "Fundiin",
            "product_items": [
                {
                    "id": self.membership,
                    "product_id": self.membership,
                    "product_name": self.membership,
                    "quantity": 1,
                    "total_price_original": self.price,
                    "total_price_promotion": 0,
                    "total_price_other": 0
                }]
        }


class CreateOrder():
    def create_order(self, crm_obj):
        obj = FundiinOrder.new(**crm_obj)
        return obj.order_id

    def call_fundiin_booking_api(self, crm_obj):
        order_id = self.create_order(crm_obj)
        body = {
            'phone_number': crm_obj['phone'],
            'amount': crm_obj['price'],
            'shop_id': SHOP_ID,
            'order_id': order_id,
        }
        res = requests.post(f'{FUNDIIN_DOMAIN}/fundiin/partner/{BRAND_NAME}-send-booking-message',
                            json=body,
                            headers={
                                'PrivateCode': PRIVATECODE,
                                'Content-Type': 'application/json'
                            })
        error = ''
        try:
            if res.status_code == 200 and res.json().get('code') == 1:
                return True, order_id
            else:
                error = res.text
                logger.exception(f'Fundiin booking api {body} {error}')
        except Exception as e:
            logger.exception(f'Fundiin booking api {body}')
            error = str(e)
        email.send_mail_async(settings.ADMIN_MAILS, 'Fundiin booking api', error, bcc_to_admins=False)
        return False, error


class FundiinRequest(View):
    def verify(self, request):
        if PRIVATECODE != request.headers.get('PrivateCode'):
            return False
        return True


class OrderDetail(FundiinRequest):
    def post(self, request):
        if not self.verify(request):
            return HttpResponse('Unauthorized', status=401)
        order_id = request.POST.get('order_id')
        shop_id = request.POST.get('shop_id')
        if not order_id:
            data = {}
            try:
                data = json.loads(request.body.decode('utf-8'))
            except:
                pass
            order_id = data.get('order_id')
            shop_id = data.get('shop_id')
        if not order_id or shop_id != SHOP_ID:
            logger.warning(f'Fundiin Error: not [order_id]: {order_id} or [shop_id] {shop_id} != {SHOP_ID}')
            return HttpResponse('Not Found', status=400)

        obj = FundiinOrder.get(order_id)
        if obj:
            return HttpResponse(json.dumps(obj.get_detail()), status=200, content_type='application/json')

        logger.warning(f'Fundiin Error: not found [order_id]: {order_id}')
        return HttpResponse('Not Found', status=400)


class UpdateOrder(FundiinRequest):
    def post(self, request):
        if not self.verify(request):
            return HttpResponse('Unauthorized', status=401)
        order_id = request.POST.get('order_id')
        shop_id = request.POST.get('shop_id')
        payment_status = request.POST.get('payment_status')
        if not order_id:
            data = {}
            try:
                data = json.loads(request.body.decode('utf-8'))
            except:
                pass
            order_id = data.get('order_id')
            shop_id = data.get('shop_id')
            payment_status = data.get('payment_status')
        if not order_id or shop_id != SHOP_ID:
            return HttpResponse('Not Found', status=400)
        try:
            no = FundiinOrder.update_status(order_id, payment_status)
            if no:
                if payment_status == 3:
                    order = FundiinOrder.get(order_id)
                    if not order.voucher:
                        FundiinPaymentView().fudiin_success_payment(order)
                return HttpResponse(json.dumps({'code': 1, 'message': 'Success'}), status=200, content_type='application/json')

            return HttpResponse(json.dumps({'code': 0, 'message': 'No row affected'}), status=200)
        except:
            return HttpResponse('Server Error', status=500)


class UpdateTag(FundiinRequest):
    def post(self, request):
        if not self.verify(request):
            return HttpResponse('Unauthorized', status=401)
        order_id = request.POST.get('order_id')
        shop_id = request.POST.get('shop_id')
        tags = request.POST.get('tags')
        if not order_id:
            data = {}
            try:
                data = json.loads(request.body.decode('utf-8'))
            except:
                pass
            order_id = data.get('order_id')
            shop_id = data.get('shop_id')
            tags = data.get('tags')
        if not order_id or shop_id != SHOP_ID:
            return HttpResponse('Not Found', status=400)
        try:
            no = FundiinOrder.update_tag(order_id, tags)
            if no:
                return HttpResponse(json.dumps({'code': 1, 'message': 'Success'}), status=200, content_type='application/json')

            return HttpResponse(json.dumps({'code': 0, 'message': 'No row affected'}), status=200)
        except:
            return HttpResponse('Server Error', status=500)


class FundiinOrderView(BaseListView):
    _models = FundiinOrder
    null = False
    prefix = 'VN'
    keys = ['updated', 'order_id', 'phone', 'email', 'price', 'membership', 'voucher', 'created']
    _template = 'vn/free_voucher.html'
    re_phone = re.compile("^[+]?[0-9]{2,15}$")
    title = 'Fundiin Order'
    description = 'List of payment order via Fundiin'


class FundiinPaymentView(BasePaymentMultiVN):
    def fudiin_success_payment(self, order):
        # Send voucher to user
        order_no = order.order_id
        crm_id = order.crm_id
        _type = order.type
        customer_name = order.name
        customer_country = 'VN'
        discount_code = order.discount_code
        lead_source = order.lead_source
        vnd_amount = order.price
        membership = order.membership
        price_reducing_code = order.second_discount_code
        customer_email = order.email
        phone = order.phone
        quantity = 1
        device = ''
        payment_info = {
            'data': {
                'order_no': order_no,
                'status': order.payment_status_meaning,
                'tag': order.tag
            },
            'data_order': FundiinOrder.get_data(order_no),
        }
        method = 'FUNDIIN'
        v = self.success_payment(order_no, crm_id, _type, customer_name, customer_country, customer_email, phone,
                                 lead_source, discount_code, price_reducing_code, membership, quantity,
                                 vnd_amount, 'vnd',
                                 device, method, payment_info)
        try:
            if v:
                order.voucher = ','.join(v)
                order.save()
            encrypt_order_email_md5(order_no, FundiinOrder)
        except:
            logger.exception('Fundiin - save voucher to db failed!')
