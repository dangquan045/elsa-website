import json
import logging

from django.conf import settings
from django.db import models
from django.http import HttpResponse, JsonResponse
from django.shortcuts import render

from api.models import ElsaModel
from elsawebsite.discount_plan import DiscountFirst
from elsawebsite.payment.paypal_payment import NewPayPal
from elsawebsite.utils import payment_portal, email

logger = logging.getLogger(__name__)


class PaypalB2BOrder(ElsaModel):
    unique_fields = ['order_id']
    order_id = models.CharField(max_length=100, unique=True)
    discount_code = models.CharField(max_length=100, default='B2B')
    currency = models.CharField(max_length=10, default='usd')
    price = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    status = models.CharField(max_length=20, default='open')
    transaction_id = models.CharField(max_length=100, unique=True, null=True)

    @classmethod
    def exist(cls, order_id):
        if cls.objects.filter(order_id=order_id).count() > 0:
            return True
        return False

    @classmethod
    def get_or_create(cls, **kwargs):
        fields = ['order_id', 'discount_code', 'currency', 'price']
        return cls._get_or_create(fields, **kwargs)

    @classmethod
    def update_or_create(cls, **kwargs):
        fields = ['order_id', 'discount_code', 'currency', 'price']
        return cls._update_or_create(fields, **kwargs)

    @classmethod
    def get(cls, order_id):
        return cls._get_one(order_id=order_id)


class Paypal(NewPayPal):
    def get(self, request):
        template = 'pages/b2b/paypal.html'
        return render(request, template, {})


class CheckPaypal(NewPayPal):
    def get(self, request):
        transaction_id = request.GET.get('transaction_id')
        order_id = request.GET.get('order_no')
        if not transaction_id or not order_id:
            return HttpResponse('Not Found!', status=400)
        else:
            tx = transaction_id
            obj = PaypalB2BOrder.get(order_id)
            if not obj:
                email.send_mail_async(settings.ADMIN_MAILS, 'b2b paypal case need to check order_id',
                                      f'{transaction_id} {order_id}', bcc_to_admins=False)
                return HttpResponse('Not Found!', status=400)
            if obj.transaction_id == transaction_id:
                return HttpResponse('Processed', status=201)
            elif obj.transaction_id:
                email.send_mail_async(settings.ADMIN_MAILS, 'b2b paypal case need to check transaction_id',
                                      f'{transaction_id} {order_id}', bcc_to_admins=False)
                return HttpResponse('Not Found!', status=400)

            response_status, paypal_data = self.get_paypal_data(tx)
            if paypal_data.get('payment_status') == 'Pending':
                email.send_mail_async(settings.ADMIN_MAILS, 'b2b paypal case need to check payment_status',
                                      f'{paypal_data} {order_id}', bcc_to_admins=False)
                self.saving_pending_payment(tx, request.META.get("RAW_URI", request.path), paypal_data)
                obj.status = 'Pending'
                obj.transaction_id = transaction_id
                obj.save()
            if not paypal_data or response_status != 'SUCCESS':
                email.send_mail_async(settings.ADMIN_MAILS, 'b2b paypal case need to check transaction_id',
                                      f'{transaction_id} {order_id}', bcc_to_admins=False)
                return HttpResponse('Not Found!', status=400)

            if not self.is_match(paypal_data, obj):
                return HttpResponse('Not Found!', status=400)
            # return redirect('/')
            obj.status = paypal_data.get('payment_status')
            obj.transaction_id = transaction_id
            obj.save()
            return HttpResponse('Successful', status=200)

    def is_match(self, paypal_data, obj):
        if float(paypal_data.get('mc_gross')) != float(obj.price):
            print('paypal money not match')
            return False

        if paypal_data.get('mc_currency').lower() != obj.currency.lower():
            print('paypal currency not match')
            return False
        # item_name = str(paypal_data.get('item_name', paypal_data.get('item_name1', '')))
        # if item_name != 'ELSA for Organisation':
        #     return False
        paypal_item_number = str(paypal_data.get('item_number', paypal_data.get('item_number1', '')))
        paypal_item_number = paypal_item_number.split("-ELSASPEAK-")[-1]
        if paypal_item_number != str(obj.order_id):
            print('paypal order_no not match')
            return False
        # check_signature = payment_portal.PayPalTweak.sign(f'{round(obj.price, 2)}_{obj.order_id}_{obj.discount_code}_{obj.currency}')
        # if check_signature != paypal_data.get('custom'):
        #     print(f'paypal signature not match {round(obj.price, 2)}_{obj.order_id}_{obj.discount_code}_{obj.currency}')
        #     return False
        return True

    def post(self, request):
        try:
            order_no = request.POST['order_no']
            currency = request.POST['currency']
            price = float(request.POST['price'])
        except KeyError as e:
            return HttpResponse(f'Missing {e}', status=400)
        # Option field
        discount_code = request.POST.get('discount_code', 'B2B')
        memberships = json.loads(request.POST.get('memberships', '{}'))
        new_price, new_currency, error = self.check_price(discount_code, currency, price, memberships)
        if new_price:
            PaypalB2BOrder.update_or_create(order_id=order_no, currency=new_currency, price=new_price,
                                            discount_code=discount_code, memberships=memberships)
            print(f'{new_price}_{order_no}_{discount_code}_{new_currency}')
            signature = payment_portal.PayPalTweak.sign(f'{new_price}_{order_no}_{discount_code}_{new_currency}')
            return JsonResponse({
                'discount_code': discount_code,
                'order_no': order_no,
                'new_price': new_price,
                'currency': new_currency,
                'signature': signature,
                'message': 'ok',
            })
        else:
            return JsonResponse({
                'message': error
            })

    def check_price(self, discount_code, currency, price, memberships):
        try:
            discount_first = DiscountFirst(discount_code, currency.lower())
            plan = discount_first.plan
            print(f'[discount_first] {vars(discount_first)}')
            # double check currency
            if currency.lower() != plan.get('currency'):
                return False, False, 'Wrong currency code!'
            # double check discount code
            total_number = sum([int(v) for v in memberships.values()])
            _discount_code = 'B2BMEDIUM' if total_number > 50 else 'B2BSMALL'
            _discount_code += plan.get('lang').upper()
            if _discount_code != discount_code:
                return False, False, 'Wrong discount code!'
            # double check total price
            if currency.lower() != 'usd' or plan['currency'] == 'usd':
                prices = plan['discount_prices']
            else:
                prices = plan['usd']
            total_values = sum(map(lambda k: int(memberships[k]) * prices[k], memberships))
            if abs(total_values - float(price)) / total_values > 0.01:
                return False, False, 'Wrong price!'
            # pass, return original price or convert to usd
            if plan.get('usd_require') == 'yes':
                usd_price = plan['usd']
                total_usd = sum(map(lambda k: int(memberships[k]) * usd_price[k], memberships))
                return round(total_usd, 2), 'USD', 'ok'
            return round(price, 2), currency, 'ok'
        except Exception as e:
            logger.exception('check price')
            return False, False, str(e)
