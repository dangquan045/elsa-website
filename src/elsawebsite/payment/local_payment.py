import datetime
import uuid

from discount.models import DiscountCode
from elsawebsite.discount_plan import DiscountSecond
from elsawebsite.utils.payment_portal import MojoTweak, XenditTweak
import json
import logging

from django.conf import settings
from django.http import HttpResponse
from django.shortcuts import render

from elsawebsite.payment.base import BasePayment, validate_membership_decorator
from api.models import MojoPayment, XenditPayment
from elsawebsite.utils import payment_portal, get_ip, voucher_util
from elsawebsite.utils import email as email_sender

logger = logging.getLogger(__name__)


class BaseLocalPayment(BasePayment):
    _method = ''

    def get_fail_template(self, customer_country):
        if customer_country == 'VN':
            page_template = 'pages/paypal-vn.html'
        elif customer_country == 'JP':
            page_template = 'pages/paypal-jp.html'
        elif customer_country == 'TH':
            page_template = 'pages/paypal-th.html'
        else:
            page_template = 'pages/paypal.html'
        return page_template

    def get_template(self, customer_country):
        if customer_country == 'VN':
            page_template = 'pages/payment/new-vn.html'
        elif customer_country == 'JP':
            page_template = 'pages/payment/new-jp.html'
        elif customer_country == 'TH':
            page_template = 'pages/payment/new-th.html'
        else:
            page_template = 'pages/payment/new-en.html'
        return page_template

    @staticmethod
    def gen_voucher_list(membership, quantity, discount_percent, discount_code, amt, method='', price_reducing_code='',
                         discount_second=None, lead_source=''):
        voucher_dict = voucher_util.gen_voucher_list(membership, quantity, discount_percent, discount_code, amt)
        return voucher_dict
    
    def success_payment(self, order_no, crm_id, _type, customer_name, customer_country, customer_email, phone,
                        lead_source, discount_code, price_reducing_code, membership, quantity, amount, currency, device,
                        method, payment_info):
        # TODO: use this function for paypal
        try:
            voucher_created = voucher_util.check_voucher_created(order_no)
        except Exception as e:
            logger.exception("check_voucher_created {}".format(order_no))
            voucher_created = False

        if not voucher_created:
            ratio, usd_amount = self.ratio_convert_to_usd(amount, currency)
            discount_percent = self.get_discount_percent(discount_code, currency, amount, membership)
            if price_reducing_code:
                DiscountCode.count_apply(price_reducing_code)
            discount_second = DiscountSecond(price_reducing_code)
            discount_second.mark_unique_code_used(membership=membership, method=method,
                                                  price=amount, prefix=discount_code, lead_source=lead_source)

            voucher_dict = voucher_util.gen_voucher_list(membership, quantity, discount_percent, discount_code,
                                                         usd_amount)
            voucher_list = self.list_from_dict(voucher_dict, add_membership_info=True, lang='en')
            voucher_dict_bogo = self.gen_voucher_bogo(membership, quantity, discount_code, method=self._method)
            voucher_list_bogo = self.list_from_dict(voucher_dict_bogo, add_membership_info=True, lang='en')
            _membership_amount = usd_amount
            formatted_date = datetime.datetime.now().strftime("%Y-%m-%d")
            package_dict = {
                membership: {
                    'quantity': quantity,
                    'amount': amount,
                    'currency': currency,
                    'vouchers': voucher_list,
                    'usd': usd_amount,
                    'usd_ratio': ratio
                }
            }
            for name in voucher_dict_bogo:
                if name not in package_dict:
                    package_dict[name] = {
                        'quantity': 1,
                        'price': 0,
                        'amount': 0,
                        'currency': currency,
                        'vouchers': voucher_dict_bogo[name],
                        'usd': 0,
                        'usd_ratio': 1
                    }

            voucher_list += voucher_list_bogo
            voucher_util.post_to_dynamodb(order_no, discount_percent, voucher_list, customer_email, str(discount_code),
                                          str(membership))
            self.send_email(customer_name, customer_email, voucher_list,
                            discount_code, customer_country)
            self.post_to_rev_tracking_global(order_no, discount_percent, voucher_list, customer_email,
                                             discount_code,
                                             membership, _membership_amount, formatted_date=formatted_date,
                                             device=device,
                                             price_reducing_code=price_reducing_code, method=method,
                                             package_dict=package_dict,
                                             lead_source=lead_source)
            self.post_to_gsheet_global(order_no, discount_percent, voucher_list, customer_email, discount_code,
                                       membership, _membership_amount, formatted_date=formatted_date, device=device,
                                       price_reducing_code=price_reducing_code, method=method,
                                       package_dict=package_dict,
                                       lead_source=lead_source)

            self.save_payment(crm_id, lead_source, method.lower(),
                              user_info={'name': customer_name, 'email': customer_email, 'phone': phone,
                                         'type': _type, 'country': customer_country},
                              payment_info=payment_info,
                              discount_info={'voucher': voucher_list, 'membership': membership,
                                             'amount': amount, 'currency': currency,
                                             'discount_code': discount_code,
                                             'price_reducing_code': price_reducing_code,
                                             'usd': usd_amount,
                                             'usd_ratio': ratio,
                                             },
                              campaign_info={})
            return voucher_list

        return voucher_util.get_voucher_list(order_no)


class MojoReturn(BaseLocalPayment):
    _tweak = MojoTweak
    _method = settings.INSTAMOJO_METHOD
    _country_code = 'IN'
    _default_currency = 'INR'

    # OPTIONS: handle voucher at GET or POST? Depend on which request come first. According to log dna:
    # May 25 04:33:53 [elsawebsite.utils.throttling:33] [RAW_URI: /payment/notify_mojo]
    # May 25 04:33:58 [elsawebsite.utils.throttling:33] [RAW_URI: /payment/new-payment/thank-you/mojo?
    # OPTION 1 [first choose]: handle on GET (better user experience),
    # POST to save payment and run cron to re-check (like handling paypal)
    # - but paypal also wait few seconds before redirecting)
    # OPTION 2 [best - final]: POST handle, like payoo, momo, GET wait for voucher -> dynamo issue (-> cache)
    # TODO: know which request came first and then let the later request bypass/waiting

    def get_order_no(self, _id, payment_info):
        # unique id on dynamodb table
        return self._tweak.build_order_no(_id)

    def payment_info_checking(self, payment_info):
        if payment_info and payment_info.get('success') \
                and payment_info.get('payment_request', {}).get('status') == 'Completed':
            return True

    def handle_voucher(self, payment_request_id, payment_info):
        if self.payment_info_checking(payment_info):
            payments = payment_info.get('payment_request', {}).get('payments')
            if len(payments) > 0:
                payment = payments[0]
            else:
                payment = {}
            quantity = 1
            device = ''
            method = self._method
            # customer_name = payment_info.get('payment_request', {}).get('buyer_name') or payment.get(
            #     'buyer_name') or 'Mr/Ms'
            customer_name = payment.get('buyer_name') or 'Mr/Ms'
            # customer_email = payment_info.get('payment_request', {}).get('email') or payment.get('buyer_email') \
            #                  or 'Missing Email'

            customer_email = payment.get('buyer_email') or 'Missing Email'
            phone = payment.get('buyer_phone') or ''
            amount = payment_info.get('payment_request', {}).get('amount')
            if amount != payment.get('amount'):
                logger.warning(f'mojo case need to check status: {payment_info}')
                email_sender.send_mail_async(settings.ADMIN_MAILS, 'mojo case need to check amount', f'{payment_info}')
            currency = payment_info.get('payment_request', {}).get('currency') or payment.get('currency') \
                       or self._default_currency

            order_no = self.get_order_no(payment_request_id, payment_info)
            crm_id, membership, phone, c_email, discount_code, price_reducing_code, data_type, name, lead_source = \
                self._tweak.get_user_info(order_no)
            voucher_list = self.success_payment(order_no, crm_id, data_type, customer_name, self._country_code,
                                                customer_email, phone,
                                                lead_source, discount_code, price_reducing_code, membership,
                                                quantity,
                                                float(amount), currency.lower(),
                                                device, method, payment_info)
            return voucher_list
        return []

    def GET_checking(self, payment_info):
        return self.payment_info_checking(payment_info)

    def get(self, request):
        """
        Wait for voucher being created and show customer
        :param request: from momo portal
        :return:
        """
        country = get_ip(request)
        page_template = self.get_template(country)
        fail_template = self.get_fail_template(country)
        payment_id = request.GET.get('payment_id')
        payment_status = request.GET.get('payment_status')
        payment_request_id = request.GET.get('payment_request_id')
        if not payment_id:
            return render(request, fail_template,
                          {"error_message": "Your payment did not go through. Please try again"})
        try:
            payment_info = payment_portal.get_mojo_payment(payment_request_id)
            # Handling voucher on POST notification
            # Here thank-you page wait for voucher created
            if self.GET_checking(payment_info):
                try:
                    order_no = self.get_order_no(payment_request_id, payment_info)
                    voucher_util.wait_for_voucher(order_no)
                except:
                    logger.exception('wait_for_voucher on mojo thankyou api')
                    return render(request, fail_template,
                                  {"error_message": "Sorry, system timeout. Please contact us if you need support!"})
                voucher_list = voucher_util.get_voucher_list(order_no)
                if voucher_list:
                    payments = payment_info.get('payment_request', {}).get('payments')
                    if len(payments) > 0:
                        payment = payments[0]
                    else:
                        payment = {}
                    customer_name = payment_info.get('payment_request', {}).get('buyer_name') or payment.get(
                        'buyer_name') or ''
                    customer_email = 'EMAIL'
                    return render(request, page_template,
                                  {"voucher_list": voucher_list, "customer_email": customer_email,
                                   'name': customer_name,
                                   'discount_code': 'ELSA INDIA', "is_auto_redeem": False, "method": "instamojo"})
            else:
                pass

        except:
            logger.exception('MojoReturn get')
            pass
        return render(request, fail_template,
                      {"error_message": "Your payment did not go through. Please try again"})


# @log_api_method
class MojoNotify(MojoReturn):
    def post(self, request):
        data = request.POST.dict()
        # [HTTP_CF_CONNECTING_IP None] |
        # [HTTP_X_FORWARDED_FOR: 13.234.252.41, 10.21.1.221] |
        # [AGENT: Instamojo-Webhook/1.0] (stag: [AGENT: python-requests/2.24.0]) ->TODO: UNDO RELEASING CLOUDFLARE RULE
        # {'amount': '499.00', 'buyer': 'sikha4work@gmail.com', 'buyer_name': 'Sikha Chakraborty',
        #  'buyer_phone': '+918392059201', 'currency': 'INR', 'fees': '9.48',
        #  'longurl': 'https://www.instamojo.com/@elsain/6930efd7666d46bf8832668ef92bdfb5',
        #  'payment_id': 'MOJO3420981880303025', 'payment_request_id': '6930efd7666d46bf8832668ef92bdfb5',
        #  'purpose': 'one_month_credit', 'shorturl': 'https://imjo.in/eXwHb6', 'status': 'Credit',
        #  'mac': 'deb4cb93ff76cee3f063481bea2a6c6ef23147dd'}
        # TODO: save and create cronjob
        payment_request_id = data.get('payment_request_id')
        payment_info = payment_portal.get_mojo_payment(payment_request_id)  # To avoid being hacked - find payment info
        issue = None
        # May 26 (Louis): move handling voucher from GET to POST
        voucher_list = self.handle_voucher(payment_request_id, payment_info)
        logger.info(f'Mojo {payment_request_id} {voucher_list}')
        if payment_info and payment_info.get('success'):
            if payment_info.get('payment_request', {}).get('status') == 'Completed':
                order_no = payment_request_id
            else:
                logger.warning(f'mojo case need to check status: {payment_info}')
                email_sender.send_mail_async(settings.ADMIN_MAILS, 'mojo case need to check status',
                                      f'{payment_info} {data}')
                issue = payment_info.get('payment_request', {}).get('status')
            # crm_id, membership, phone, payer_email, discount_code, price_reducing_code, \
            # data_type, name, lead_source = payment_portal.MojoTweak.get_user_info(payment_request_id)
            order_no = self.get_order_no(payment_request_id, payment_info)
            crm_id, membership, phone, payer_email, discount_code, price_reducing_code, data_type, name, lead_source = \
                self._tweak.get_user_info(order_no)
            MojoPayment.get_or_create(transaction_id=payment_request_id, issue=issue,
                                      email=payer_email, crm_id=crm_id,
                                      payment_info=payment_info,
                                      voucher=','.join(voucher_list))
        else:
            pass
        return HttpResponse('[accepted]')


# @log_api_method
class XenditNotify(MojoNotify):
    _tweak = XenditTweak
    _method = settings.XENDIT_METHOD
    _country_code = 'ID'
    _default_currency = 'IDR'

    def payment_info_checking(self, payment_info):
        if payment_info and payment_info.get('status') in ('PAID', 'SETTLED'):
            return True

    def handle_voucher(self, crm_id, payment_info):
        if self.payment_info_checking(payment_info):
            quantity = 1
            device = ''
            method = self._method
            customer_name = 'Mr/Ms'
            customer_email = payment_info.get('payer_email') or 'Missing Email'
            phone = ''
            amount = payment_info.get('amount')
            currency = payment_info.get('currency') or self._default_currency

            order_no = self.get_order_no(crm_id, payment_info)
            invoice_id, membership, phone, c_email, discount_code, price_reducing_code, data_type, name, lead_source = \
                self._tweak.get_user_info(order_no)
            customer_email = c_email
            customer_name = name
            voucher_list = self.success_payment(order_no, crm_id, data_type, customer_name, self._country_code,
                                                customer_email, phone,
                                                lead_source, discount_code, price_reducing_code, membership,
                                                quantity,
                                                amount, currency.lower(),
                                                device, method, payment_info)
            return voucher_list
        return []

    def get(self, request):
        """
        Wait for voucher being created and show customer
        :param request: crm_id
        :return:
        """
        country = get_ip(request)
        page_template = self.get_template(country)
        fail_template = self.get_fail_template(country)
        crm_id = request.GET.get('crm_id')
        order_no = self.get_order_no(crm_id, None)
        invoice_id, membership, phone, c_email, discount_code, price_reducing_code, data_type, name, lead_source = \
            self._tweak.get_user_info(order_no)
        if not invoice_id:
            return render(request, fail_template,
                          {"error_message": "Your payment did not go through. Please try again"})
        try:
            payment_info = payment_portal.get_xendit_payment(invoice_id)
            # Handling voucher on POST notification
            # Here thank-you page wait for voucher created
            if self.GET_checking(payment_info):
                try:
                    voucher_util.wait_for_voucher(order_no)
                except:
                    logger.exception('wait_for_voucher on xendit thankyou api')
                    return render(request, fail_template,
                                  {"error_message": "Sorry, system timeout. Please contact us if you need support!"})
                voucher_list = voucher_util.get_voucher_list(order_no)
                if voucher_list:
                    customer_name = name
                    customer_email = 'EMAIL'
                    return render(request, page_template,
                                  {"voucher_list": voucher_list, "customer_email": customer_email,
                                   'name': customer_name,
                                   'discount_code': 'ELSA INDONESIA', "is_auto_redeem": False, "method": "xendit"})
            else:
                pass

        except:
            logger.exception('Xendit get')
            pass
        return render(request, fail_template,
                      {"error_message": "Your payment did not go through. Please try again"})

    def post(self, request):
        data = json.loads(request.body.decode('utf-8'))
        # [HTTP_CF_CONNECTING_IP 52.41.247.32] |
        # [HTTP_X_FORWARDED_FOR: 172.68.189.113, 10.10.1.191] |
        # [AGENT: axios/0.21.0]
        # POST: {}
        # BODY: b'{"id":"579c8d61f23fa4ca35e52da4","external_id":"invoice_123124123",
        # "user_id":"5781d19b2e2385880609791c","is_high":true,
        # "payment_method":"BANK_TRANSFER","status":"PAID","merchant_name":"Xendit",
        # "amount":50000,"paid_amount":50000,"bank_code":"PERMATA",
        # "paid_at":"2016-10-12T08:15:03.404Z","payer_email":"wildan@xendit.co",
        # "description":"This is a description",
        # "adjusted_received_amount":47500,
        # "fees_paid_amount":0,"updated":"2016-10-10T08:15:03.404Z",
        # "created":"2016-10-10T08:15:03.404Z",
        # "currency":"IDR","payment_channel":"PERMATA","payment_destination":"888888888888"}'
        # TODO: save and create cronjob
        payment_request_id = data.get('id')
        crm_id = data.get('external_id')
        payer_email = data.get('payer_email')
        payment_info = payment_portal.get_xendit_payment(payment_request_id)  # To avoid being hacked-find payment info
        order_no = self.get_order_no(crm_id, payment_info)
        issue = None
        # May 26 (Louis): move handling voucher from GET to POST
        voucher_list = self.handle_voucher(crm_id, payment_info)
        logger.info(f'Xendit {crm_id} {payment_request_id} {voucher_list}')
        if payment_info:
            if payment_info.get('status') not in ('PAID', 'SETTLED'):
                logger.warning(f'xendit case need to check status: {payment_info}')
                email_sender.send_mail_async(settings.ADMIN_MAILS, 'xendit case need to check status',
                                      f'{payment_info} {data}')
                issue = payment_info.get('status')
            # crm_id, membership, phone, payer_email, discount_code, price_reducing_code, \
            # data_type, name, lead_source = self._tweak.get_user_info(order_no)
            XenditPayment.get_or_create(transaction_id=payment_request_id, issue=issue,
                                        email=payer_email, crm_id=crm_id,
                                        payment_info=payment_info,
                                        voucher=','.join(voucher_list))
        else:
            pass
        return HttpResponse('[accepted]')


@validate_membership_decorator
class MojoUrl(BasePayment):
    http_method_names = ['get']
    get_api = 'gen mojo payment url'
    prefix_default = 'INFIN'

    def get(self, request):
        membership = request.GET.get('membership', '')
        email = request.GET.get('email', '')
        record_id = request.GET.get('record_id', '')
        name = request.GET.get('name', '')
        phone = request.GET.get('phone', '')
        discount_code = request.GET.get('discount_code', self.prefix_default)
        currency = request.POST.get('currency', '')
        _type = request.GET.get('type', 'LEAD')
        lead_source = request.GET.get('lead_source', '')
        if not record_id:
            record_id = f"{settings.NON_ZOHO_PREFIX}{uuid.uuid4()}"
        order_description, amount = self.get_first_discount_amount_and_description(membership, discount_code=discount_code, currency=currency)
        pay_url = payment_portal.generate_mojo_url(record_id, membership, amount, order_description,
                                                   discount_code, email, phone, name, _type, lead_source=lead_source,
                                                   )
        return HttpResponse(json.dumps({'pay_url': pay_url}), content_type='application/json')


@validate_membership_decorator
class XenditUrl(BasePayment):
    http_method_names = ['get']
    get_api = 'gen xendit payment url'
    prefix_default = 'INFID'
    default_currency = 'Rp'

    def get(self, request):
        membership = request.GET.get('membership', '')
        email = request.GET.get('email', '')
        record_id = request.GET.get('record_id', '')
        name = request.GET.get('name', '')
        phone = request.GET.get('phone', '')
        discount_code = request.GET.get('discount_code', self.prefix_default)
        currency = request.POST.get('currency', '')
        _type = request.GET.get('type', 'LEAD')
        lead_source = request.GET.get('lead_source', '')
        if not record_id:
            record_id = f"{settings.NON_ZOHO_PREFIX}{uuid.uuid4()}"
        order_description, amount = self.get_first_discount_amount_and_description(membership, discount_code=discount_code, currency=currency)
        pay_url = payment_portal.generate_xendit_url(record_id, membership, amount, order_description,
                                                     discount_code, email, phone, name, _type, lead_source=lead_source,
                                                     )
        return HttpResponse(json.dumps({'pay_url': pay_url}), content_type='application/json')
